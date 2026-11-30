"""
Training Pipeline for SyncMate Contract Guard In-House ML Models.
Trains 5 models from scratch using only open-source libraries:
  0. Lease vs Not-a-Lease Binary Classifier
  1. Multi-Label Clause Risk Classifier (compares OvR LogReg, Calibrated LinearSVC, ComplementNB; picks best macro-F1)
  2. Clause Severity Classifier (NONE/LOW/MEDIUM/HIGH/CRITICAL)
  3. Sequence Tagger CRF Field Extractor (sklearn-crfsuite)
  4. Document-Level Risk Score Regressor & Level Classifier (GradientBoosting)

Usage:
  python -m ml.contract_guard.train --all
"""

import argparse
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from typing import Dict, List, Tuple

import joblib
import numpy as np
import sklearn
import sklearn_crfsuite
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupKFold
from sklearn.multiclass import OneVsRestClassifier
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.svm import LinearSVC

from ml.contract_guard.clause_metadata import CATEGORIES, SEVERITY_LEVELS
from ml.contract_guard.ner_utils import (
    extract_spans_from_bio,
    parse_duration_days,
    parse_duration_months,
    parse_indian_number,
    sent2features,
    tokenize_text,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LABELED_DIR = os.path.join(BASE_DIR, "data", "labeled")
SPLITS_DIR = os.path.join(BASE_DIR, "data", "splits")
ARTIFACTS_DIR = os.path.join(BASE_DIR, "artifacts")


def load_jsonl(path: str) -> List[Dict]:
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def make_tfidf_union() -> FeatureUnion:
    return FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 3), max_features=16000, sublinear_tf=True, min_df=2)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=18000, sublinear_tf=True, min_df=3)),
    ])


def train_lease_classifier(doc_type_rows: List[Dict]) -> Pipeline:
    texts = [r["text"] for r in doc_type_rows]
    y = np.array([int(r["is_lease"]) for r in doc_type_rows])
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=6000, sublinear_tf=True)),
        ("clf", CalibratedClassifierCV(LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced"), cv=3)),
    ])
    pipe.fit(texts, y)
    return pipe


def tune_per_category_thresholds(y_true: np.ndarray, y_prob: np.ndarray) -> Dict[str, float]:
    thresholds: Dict[str, float] = {}
    candidates = np.linspace(0.45, 0.85, 17)
    for idx, cat in enumerate(CATEGORIES):
        best_thr = 0.50
        best_f1 = -1.0
        yt = y_true[:, idx]
        yp = y_prob[:, idx]
        for thr in candidates:
            pred = (yp >= thr).astype(int)
            score = f1_score(yt, pred, zero_division=0)
            if score > best_f1:
                best_f1 = score
                best_thr = float(thr)
        thresholds[cat] = round(best_thr, 3)
    return thresholds


def train_clause_classifier(train_rows: List[Dict], val_rows: List[Dict]) -> Tuple[Pipeline, Dict[str, float], Dict]:
    mlb = MultiLabelBinarizer(classes=CATEGORIES)
    Y_train = mlb.fit_transform([r["labels"] for r in train_rows])
    Y_val = mlb.transform([r["labels"] for r in val_rows])

    X_train = [r["clause_text"] for r in train_rows]
    X_val = [r["clause_text"] for r in val_rows]
    groups = np.array([r["template_id"] for r in train_rows])

    # Baseline GroupKFold CV check on LogReg
    gkf = GroupKFold(n_splits=3)
    cv_scores = []
    for tr_i, va_i in gkf.split(X_train, Y_train, groups=groups):
        p_cv = Pipeline([
            ("tfidf", make_tfidf_union()),
            ("clf", OneVsRestClassifier(LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced"))),
        ])
        p_cv.fit([X_train[i] for i in tr_i], Y_train[tr_i])
        pred_cv = p_cv.predict([X_train[i] for i in va_i])
        cv_scores.append(f1_score(Y_train[va_i], pred_cv, average="macro", zero_division=0))
    print(f"[*] GroupKFold (k=3) LogReg Macro-F1: {np.mean(cv_scores):.4f}")

    candidates = {
        "OvR_LogisticRegression": Pipeline([
            ("tfidf", make_tfidf_union()),
            ("clf", OneVsRestClassifier(LogisticRegression(C=2.5, max_iter=1000, class_weight="balanced"))),
        ]),
        "OvR_Calibrated_LinearSVC": Pipeline([
            ("tfidf", make_tfidf_union()),
            ("clf", OneVsRestClassifier(CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced"), cv=3))),
        ]),
        "OvR_ComplementNB": Pipeline([
            ("tfidf", make_tfidf_union()),
            ("clf", OneVsRestClassifier(ComplementNB(alpha=0.5))),
        ]),
    }

    comparison = {}
    best_name = None
    best_model = None
    best_macro_f1 = -1.0
    best_thresholds = {}

    for name, pipe in candidates.items():
        t0 = time.time()
        pipe.fit(X_train, Y_train)
        probs = pipe.predict_proba(X_val)
        thrs = tune_per_category_thresholds(Y_val, probs)
        preds = np.zeros_like(Y_val)
        for idx, cat in enumerate(CATEGORIES):
            preds[:, idx] = (probs[:, idx] >= thrs[cat]).astype(int)
        macro_f1 = float(f1_score(Y_val, preds, average="macro", zero_division=0))
        micro_f1 = float(f1_score(Y_val, preds, average="micro", zero_division=0))
        elapsed = round(time.time() - t0, 2)
        comparison[name] = {"val_macro_f1": round(macro_f1, 4), "val_micro_f1": round(micro_f1, 4), "fit_sec": elapsed}
        print(f"    -> {name}: val_macro_f1={macro_f1:.4f}, val_micro_f1={micro_f1:.4f} ({elapsed}s)")
        if macro_f1 > best_macro_f1:
            best_macro_f1 = macro_f1
            best_name = name
            best_model = pipe
            best_thresholds = thrs

    print(f"[*] Selected best clause classifier: {best_name} (val_macro_f1={best_macro_f1:.4f})")
    return best_model, best_thresholds, {"selected": best_name, "cv_macro_f1": round(float(np.mean(cv_scores)), 4), "candidates": comparison}


def train_severity_model(train_rows: List[Dict]) -> Pipeline:
    X_train = [r["clause_text"] for r in train_rows]
    y_train = [r["severity"] for r in train_rows]
    pipe = Pipeline([
        ("tfidf", make_tfidf_union()),
        ("clf", CalibratedClassifierCV(LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced"), cv=3)),
    ])
    pipe.fit(X_train, y_train)
    return pipe


def train_crf_extractor(ner_rows: List[Dict]) -> sklearn_crfsuite.CRF:
    X = [sent2features(r["tokens"]) for r in ner_rows]
    y = [r["tags"] for r in ner_rows]
    crf = sklearn_crfsuite.CRF(
        algorithm="lbfgs",
        c1=0.1,
        c2=0.1,
        max_iterations=120,
        all_possible_transitions=True,
    )
    crf.fit(X, y)
    return crf


def build_doc_features(
    doc_text: str,
    clause_model: Pipeline,
    severity_model: Pipeline,
    crf_model: sklearn_crfsuite.CRF,
    thresholds: Dict[str, float],
) -> np.ndarray:
    """Computes the document-level feature vector used by the Document Risk Model."""
    clauses = [c.strip() for c in re.split(r"(?<=[.!?\n])\s+", doc_text) if len(c.strip()) > 10]
    if not clauses:
        clauses = [doc_text.strip() or "empty"]

    probs = clause_model.predict_proba(clauses)  # shape (N_clauses, 18)
    sev_preds = severity_model.predict(clauses)

    # 1. Per-category max probability (18 features)
    max_cat_probs = np.max(probs, axis=0)

    # 2. Count of flagged clauses per risky category & severity counts
    risky_indices = [i for i, c in enumerate(CATEGORIES) if c != "SAFE_STANDARD"]
    flagged_count = 0
    for row_p in probs:
        if any(row_p[i] >= thresholds[CATEGORIES[i]] for i in risky_indices):
            flagged_count += 1

    sev_counts = np.array([
        sum(1 for s in sev_preds if s == lvl)
        for lvl in SEVERITY_LEVELS
    ], dtype=float)

    # 3. CRF field extraction features
    tokens = tokenize_text(doc_text)
    tags = crf_model.predict_single(sent2features(tokens)) if tokens else []
    spans = extract_spans_from_bio(tokens, tags)

    rent_val = parse_indian_number(spans["RENT_AMOUNT"][0]) if spans.get("RENT_AMOUNT") else None
    dep_val = parse_indian_number(spans["DEPOSIT_AMOUNT"][0]) if spans.get("DEPOSIT_AMOUNT") else None
    notice_days = parse_duration_days(spans["NOTICE_PERIOD"][0]) if spans.get("NOTICE_PERIOD") else None
    lock_months = parse_duration_months(spans["LOCK_IN_PERIOD"][0]) if spans.get("LOCK_IN_PERIOD") else None

    missing_rent = 1.0 if rent_val is None else 0.0
    missing_dep = 1.0 if dep_val is None else 0.0
    missing_notice = 1.0 if notice_days is None else 0.0
    dep_rent_ratio = (dep_val / rent_val) if (rent_val and rent_val > 0 and dep_val is not None) else 0.0
    lock_val = float(lock_months) if lock_months is not None else 0.0
    short_notice_flag = 1.0 if (notice_days is not None and notice_days < 15) else 0.0

    extra_feats = np.array([
        float(flagged_count),
        float(len(clauses)),
        missing_rent,
        missing_dep,
        missing_notice,
        min(dep_rent_ratio, 20.0),
        lock_val,
        short_notice_flag,
    ], dtype=float)

    return np.concatenate([max_cat_probs, sev_counts, extra_feats])


def train_document_risk_model(
    docs: List[Dict],
    clause_model: Pipeline,
    severity_model: Pipeline,
    crf_model: sklearn_crfsuite.CRF,
    thresholds: Dict[str, float],
) -> Tuple[GradientBoostingRegressor, GradientBoostingClassifier]:
    X_doc = np.vstack([
        build_doc_features(d["text"], clause_model, severity_model, crf_model, thresholds)
        for d in docs
    ])
    y_score = np.array([float(d["risk_score"]) for d in docs])
    y_level = np.array([d["risk_level"] for d in docs])

    reg = GradientBoostingRegressor(n_estimators=120, max_depth=3, learning_rate=0.08, random_state=42)
    reg.fit(X_doc, y_score)

    clf = GradientBoostingClassifier(n_estimators=100, max_depth=3, learning_rate=0.08, random_state=42)
    clf.fit(X_doc, y_level)
    return reg, clf


def next_version_number() -> int:
    if not os.path.exists(ARTIFACTS_DIR):
        return 1
    versions = []
    for fn in os.listdir(ARTIFACTS_DIR):
        m = re.match(r"model_v(\d+)\.joblib$", fn)
        if m:
            versions.append(int(m.group(1)))
    return (max(versions) + 1) if versions else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Train SyncMate Contract Guard In-House ML Models")
    parser.add_argument("--all", action="store_true", help="Train all 5 models and save versioned artifact")
    parser.add_argument("--promote", action="store_true", help="Automatically set new version as latest active model")
    args = parser.parse_args()

    t_start = time.time()
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)

    train_rows = load_jsonl(os.path.join(SPLITS_DIR, "train.jsonl"))
    val_rows = load_jsonl(os.path.join(SPLITS_DIR, "val.jsonl"))
    ner_rows = load_jsonl(os.path.join(LABELED_DIR, "field_ner.jsonl"))
    doc_type_rows = load_jsonl(os.path.join(LABELED_DIR, "doc_type_dataset.jsonl"))
    docs = load_jsonl(os.path.join(LABELED_DIR, "documents.jsonl"))

    print("[1/5] Training Lease vs Not-a-Lease Binary Classifier...")
    lease_model = train_lease_classifier(doc_type_rows)

    print("[2/5] Training & Comparing Multi-Label Clause Risk Classifiers...")
    clause_model, thresholds, model_selection_info = train_clause_classifier(train_rows, val_rows)

    print("[3/5] Training Severity Classifier...")
    severity_model = train_severity_model(train_rows)

    print("[4/5] Training CRF Field Extractor (sklearn-crfsuite)...")
    crf_model = train_crf_extractor(ner_rows)

    print("[5/5] Training Document Risk Score Regressor & Level Classifier...")
    doc_reg, doc_clf = train_document_risk_model(docs, clause_model, severity_model, crf_model, thresholds)

    version_num = next_version_number()
    version_str = f"v{version_num}"
    artifact_path = os.path.join(ARTIFACTS_DIR, f"model_{version_str}.joblib")
    metadata_path = os.path.join(ARTIFACTS_DIR, f"metadata_{version_str}.json")

    bundle = {
        "model_version": version_str,
        "categories": CATEGORIES,
        "severity_levels": SEVERITY_LEVELS,
        "thresholds": thresholds,
        "lease_model": lease_model,
        "clause_model": clause_model,
        "severity_model": severity_model,
        "crf_model": crf_model,
        "doc_risk_regressor": doc_reg,
        "doc_risk_classifier": doc_clf,
    }
    joblib.dump(bundle, artifact_path, compress=3)

    total_time = round(time.time() - t_start, 2)
    data_hash = file_sha256(os.path.join(LABELED_DIR, "clauses.jsonl"))

    metadata = {
        "model_version": version_str,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "training_time_sec": total_time,
        "clauses_dataset_sha256": data_hash,
        "train_size": len(train_rows),
        "val_size": len(val_rows),
        "model_selection": model_selection_info,
        "thresholds": thresholds,
        "libraries": {
            "scikit-learn": sklearn.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
    }
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    with open(os.path.join(ARTIFACTS_DIR, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    latest_file = os.path.join(ARTIFACTS_DIR, "latest.txt")
    if args.promote or not os.path.exists(latest_file):
        with open(latest_file, "w", encoding="utf-8") as f:
            f.write(version_str)

    print(f"[*] Saved {artifact_path} in {total_time}s (data_hash={data_hash[:12]}...)")


if __name__ == "__main__":
    main()

