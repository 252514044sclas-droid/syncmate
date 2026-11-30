"""
Honest Evaluation & Model Comparison Script for SyncMate Contract Guard.
Evaluates on BOTH the untouched grouped test split AND the separate Hard Set.
Saves metrics.json and evaluation_report.md, including:
  - Per-category precision / recall / F1
  - Macro & micro F1
  - Severity confusion matrix
  - Calibration metrics (Brier score + reliability bins)
  - 20 worst mistakes (error analysis)
  - Learning curve vs training-set size
  - Loud overfitting warning if Hard Set lags significantly behind test split
"""

import argparse
import json
import os
import random
from typing import Dict, List, Tuple

import joblib
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MultiLabelBinarizer

from ml.contract_guard.clause_metadata import CATEGORIES, SEVERITY_LEVELS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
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


def get_latest_version_tag() -> str:
    latest_path = os.path.join(ARTIFACTS_DIR, "latest.txt")
    if os.path.exists(latest_path):
        with open(latest_path, "r", encoding="utf-8") as f:
            tag = f.read().strip()
            if tag:
                return tag
    return "v1"


def evaluate_split(bundle: Dict, rows: List[Dict], split_name: str) -> Dict:
    mlb = MultiLabelBinarizer(classes=CATEGORIES)
    Y_true = mlb.fit_transform([r["labels"] for r in rows])
    texts = [r["clause_text"] for r in rows]

    clause_model = bundle["clause_model"]
    thresholds = bundle["thresholds"]
    probs = clause_model.predict_proba(texts)

    Y_pred = np.zeros_like(Y_true)
    for idx, cat in enumerate(CATEGORIES):
        Y_pred[:, idx] = (probs[:, idx] >= thresholds[cat]).astype(int)

    macro_f1 = float(f1_score(Y_true, Y_pred, average="macro", zero_division=0))
    micro_f1 = float(f1_score(Y_true, Y_pred, average="micro", zero_division=0))

    report = classification_report(
        Y_true, Y_pred, target_names=CATEGORIES, output_dict=True, zero_division=0
    )

    # Severity confusion matrix
    sev_true = [r["severity"] for r in rows]
    sev_pred = list(bundle["severity_model"].predict(texts))
    sev_cm = confusion_matrix(sev_true, sev_pred, labels=SEVERITY_LEVELS).tolist()
    sev_macro_f1 = float(f1_score(sev_true, sev_pred, average="macro", zero_division=0))

    # Calibration curve on flattened binary predictions
    y_flat = Y_true.ravel()
    p_flat = np.clip(probs.ravel(), 0.0, 1.0)
    brier = float(brier_score_loss(y_flat, p_flat))
    prob_true, prob_pred = calibration_curve(y_flat, p_flat, n_bins=5, strategy="uniform")

    # 20 worst mistakes (highest max probability error)
    mistakes = []
    for i, r in enumerate(rows):
        err = float(np.max(np.abs(Y_true[i] - probs[i])))
        pred_cats = [CATEGORIES[j] for j in range(len(CATEGORIES)) if Y_pred[i, j] == 1]
        if set(pred_cats) != set(r["labels"]):
            mistakes.append({
                "id": r["id"],
                "clause_text": r["clause_text"][:140],
                "true_labels": r["labels"],
                "pred_labels": pred_cats,
                "max_prob_error": round(err, 4),
            })
    mistakes.sort(key=lambda x: x["max_prob_error"], reverse=True)

    return {
        "split": split_name,
        "num_samples": len(rows),
        "macro_f1": round(macro_f1, 4),
        "micro_f1": round(micro_f1, 4),
        "severity_macro_f1": round(sev_macro_f1, 4),
        "severity_confusion_matrix": sev_cm,
        "brier_score": round(brier, 5),
        "calibration_bins": {
            "mean_predicted": [round(float(x), 4) for x in prob_pred],
            "fraction_positives": [round(float(x), 4) for x in prob_true],
        },
        "per_category": {
            cat: {
                "precision": round(report[cat]["precision"], 4),
                "recall": round(report[cat]["recall"], 4),
                "f1": round(report[cat]["f1-score"], 4),
                "support": int(report[cat]["support"]),
            }
            for cat in CATEGORIES
        },
        "worst_20_mistakes": mistakes[:20],
    }


def compute_learning_curve(train_rows: List[Dict], test_rows: List[Dict], thresholds: Dict[str, float]) -> List[Dict]:
    mlb = MultiLabelBinarizer(classes=CATEGORIES)
    Y_test = mlb.fit_transform([r["labels"] for r in test_rows])
    X_test = [r["clause_text"] for r in test_rows]

    rng = random.Random(42)
    shuffled_train = list(train_rows)
    rng.shuffle(shuffled_train)

    curve = []
    for frac in [0.25, 0.50, 0.75, 1.0]:
        n = max(50, int(len(shuffled_train) * frac))
        sub = shuffled_train[:n]
        Y_sub = mlb.transform([r["labels"] for r in sub])
        pipe = Pipeline([
            ("tfidf", FeatureUnion([
                ("word", TfidfVectorizer(ngram_range=(1, 2), max_features=8000, sublinear_tf=True)),
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=12000, sublinear_tf=True)),
            ])),
            ("clf", OneVsRestClassifier(LogisticRegression(C=2.5, max_iter=800, class_weight="balanced"))),
        ])
        pipe.fit([r["clause_text"] for r in sub], Y_sub)
        probs = pipe.predict_proba(X_test)
        Y_pred = np.zeros_like(Y_test)
        for idx, cat in enumerate(CATEGORIES):
            Y_pred[:, idx] = (probs[:, idx] >= thresholds[cat]).astype(int)
        curve.append({
            "fraction": frac,
            "train_samples": n,
            "test_macro_f1": round(float(f1_score(Y_test, Y_pred, average="macro", zero_division=0)), 4),
        })
    return curve


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Contract Guard ML Models")
    parser.add_argument("--version", type=str, default="", help="Model version tag e.g. v1 (defaults to latest)")
    parser.add_argument("--promote-if-better", action="store_true", help="Promote candidate if hard_set macro-F1 >= current")
    args = parser.parse_args()

    version = args.version or get_latest_version_tag()
    model_path = os.path.join(ARTIFACTS_DIR, f"model_{version}.joblib")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model artifact not found: {model_path}")

    bundle = joblib.load(model_path)
    train_rows = load_jsonl(os.path.join(SPLITS_DIR, "train.jsonl"))
    test_rows = load_jsonl(os.path.join(SPLITS_DIR, "test.jsonl"))
    hard_rows = load_jsonl(os.path.join(SPLITS_DIR, "hard_set.jsonl"))

    test_metrics = evaluate_split(bundle, test_rows, "grouped_test")
    hard_metrics = evaluate_split(bundle, hard_rows, "hard_set")
    learning_curve = compute_learning_curve(train_rows, test_rows, bundle["thresholds"])

    gap = test_metrics["macro_f1"] - hard_metrics["macro_f1"]
    overfit_warning = gap > 0.08
    if overfit_warning:
        print(
            f"\n[WARNING] Hard-set Macro-F1 ({hard_metrics['macro_f1']:.4f}) is {gap:.4f} lower than "
            f"Grouped Test Macro-F1 ({test_metrics['macro_f1']:.4f})! Possible template overfitting."
        )

    metrics_out = {
        "model_version": version,
        "grouped_test": test_metrics,
        "hard_set": hard_metrics,
        "learning_curve": learning_curve,
        "hard_set_gap": round(gap, 4),
        "overfitting_warning": overfit_warning,
    }
    with open(os.path.join(ARTIFACTS_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics_out, f, indent=2)

    # Markdown evaluation report
    lines = [
        f"# Contract Guard Evaluation Report ({version})",
        "",
        "## Summary Metrics",
        f"- **Grouped Test Macro-F1**: {test_metrics['macro_f1']:.4f} (Micro-F1: {test_metrics['micro_f1']:.4f}, n={test_metrics['num_samples']})",
        f"- **Hard Set Macro-F1**: {hard_metrics['macro_f1']:.4f} (Micro-F1: {hard_metrics['micro_f1']:.4f}, n={hard_metrics['num_samples']})",
        f"- **Severity Macro-F1**: Test={test_metrics['severity_macro_f1']:.4f} | HardSet={hard_metrics['severity_macro_f1']:.4f}",
        f"- **Calibration Brier Score**: Test={test_metrics['brier_score']:.5f} | HardSet={hard_metrics['brier_score']:.5f}",
        f"- **Overfitting Warning**: {'YES — check hard set gap!' if overfit_warning else 'No (gap <= 0.08)'}",
        "",
        "## Per-Category Metrics (Grouped Test vs Hard Set)",
        "| Category | Test P | Test R | Test F1 | Hard F1 |",
        "|---|---|---|---|---|",
    ]
    for cat in CATEGORIES:
        tm = test_metrics["per_category"][cat]
        hm = hard_metrics["per_category"][cat]
        lines.append(f"| {cat} | {tm['precision']:.3f} | {tm['recall']:.3f} | {tm['f1']:.3f} | {hm['f1']:.3f} |")

    lines.extend(["", "## Learning Curve", "| Train Fraction | Samples | Test Macro-F1 |", "|---|---|---|"])
    for pt in learning_curve:
        lines.append(f"| {pt['fraction']:.2f} | {pt['train_samples']} | {pt['test_macro_f1']:.4f} |")

    lines.extend(["", "## Top 20 Worst Mistakes (Hard Set)"])
    for m in hard_metrics["worst_20_mistakes"]:
        lines.append(f"- `{m['id']}` (err={m['max_prob_error']}): true={m['true_labels']} pred={m['pred_labels']} — \"{m['clause_text']}\"")

    with open(os.path.join(ARTIFACTS_DIR, "evaluation_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[*] Grouped Test -> Macro-F1={test_metrics['macro_f1']:.4f}, Micro-F1={test_metrics['micro_f1']:.4f}, Sev-F1={test_metrics['severity_macro_f1']:.4f}")
    print(f"[*] Hard Set     -> Macro-F1={hard_metrics['macro_f1']:.4f}, Micro-F1={hard_metrics['micro_f1']:.4f}, Sev-F1={hard_metrics['severity_macro_f1']:.4f}")

    if args.promote_if_better:
        current_ver = get_latest_version_tag()
        if current_ver != version and os.path.exists(os.path.join(ARTIFACTS_DIR, f"model_{current_ver}.joblib")):
            cur_bundle = joblib.load(os.path.join(ARTIFACTS_DIR, f"model_{current_ver}.joblib"))
            cur_hard = evaluate_split(cur_bundle, hard_rows, "hard_set_current")
            if hard_metrics["macro_f1"] >= cur_hard["macro_f1"]:
                with open(os.path.join(ARTIFACTS_DIR, "latest.txt"), "w", encoding="utf-8") as f:
                    f.write(version)
                print(f"[*] Promoted {version} (hard_f1={hard_metrics['macro_f1']:.4f} >= {cur_hard['macro_f1']:.4f})")
            else:
                print(f"[!] Did NOT promote {version}: hard_f1={hard_metrics['macro_f1']:.4f} < {current_ver} ({cur_hard['macro_f1']:.4f})")
        else:
            with open(os.path.join(ARTIFACTS_DIR, "latest.txt"), "w", encoding="utf-8") as f:
                f.write(version)


if __name__ == "__main__":
    main()
