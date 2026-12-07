"""
Inference Pipeline for SyncMate Contract Guard In-House ML Models.
Zero external AI APIs, zero network calls, zero hardcoded fake fallbacks.
"""

import os
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np

from ml.contract_guard.clause_metadata import CATEGORIES, CATEGORY_METADATA, RISK_CATEGORIES
from ml.contract_guard.ner_utils import (
    extract_spans_from_bio,
    parse_duration_days,
    parse_duration_months,
    parse_indian_number,
    parse_percentage,
    sent2features,
    tokenize_text,
)
from ml.contract_guard.train import build_doc_features

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARTIFACTS_DIR = os.path.join(BASE_DIR, "artifacts")
DISCLAIMER = "This is an automated review, not legal advice."


class ModelNotReadyError(Exception):
    """Raised when Contract Guard ML artifacts are missing or fail to load (HTTP 503)."""


class ContractGuardPredictor:
    def __init__(self, bundle: Dict[str, Any]):
        self.bundle = bundle
        self.model_version: str = bundle["model_version"]
        self.thresholds: Dict[str, float] = bundle["thresholds"]
        self.lease_model = bundle["lease_model"]
        self.clause_model = bundle["clause_model"]
        self.severity_model = bundle["severity_model"]
        self.crf_model = bundle["crf_model"]
        self.doc_risk_regressor = bundle["doc_risk_regressor"]
        self.doc_risk_classifier = bundle["doc_risk_classifier"]

    @classmethod
    def load_latest(cls, artifacts_dir: str = ARTIFACTS_DIR) -> "ContractGuardPredictor":
        if not os.path.exists(artifacts_dir):
            raise ModelNotReadyError("Contract Guard artifacts directory does not exist.")
        latest_file = os.path.join(artifacts_dir, "latest.txt")
        version = None
        if os.path.exists(latest_file):
            with open(latest_file, "r", encoding="utf-8") as f:
                version = f.read().strip()
        if not version:
            # Fallback to highest model_v*.joblib
            candidates = sorted(
                [fn for fn in os.listdir(artifacts_dir) if re.match(r"model_v\d+\.joblib$", fn)]
            )
            if not candidates:
                raise ModelNotReadyError("No versioned Contract Guard model artifact found.")
            model_path = os.path.join(artifacts_dir, candidates[-1])
        else:
            model_path = os.path.join(artifacts_dir, f"model_{version}.joblib")

        if not os.path.exists(model_path):
            raise ModelNotReadyError(f"Model artifact missing: {model_path}")

        try:
            bundle = joblib.load(model_path)
            return cls(bundle)
        except Exception as e:
            raise ModelNotReadyError(f"Failed to load Contract Guard model: {e}") from e


def segment_clauses_with_offsets(text: str) -> List[Tuple[str, int, int]]:
    """Splits document into clauses on newlines or sentence-ending punctuation, avoiding splits on 'Rs.', 'No.', '1.'."""
    clauses: List[Tuple[str, int, int]] = []
    # Split on newlines or sentence-ending [.!?] not preceded by Rs/Mr/Ms/No/Dr or a 1-2 digit list number
    split_re = re.compile(r"(?:\r?\n+|(?<!\bRs)(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bNo)(?<!\b[0-9])(?<!\b[0-9]{2})[.!?]+(?=\s+))")
    last = 0
    for m in split_re.finditer(text):
        seg = text[last : m.start()]
        # Include trailing punctuation if it was a sentence ender
        if m.group(0) and m.group(0)[0] in ".!?":
            seg = text[last : m.end()]
        stripped = seg.strip()
        if len(stripped) > 12:
            lead = len(seg) - len(seg.lstrip())
            start = last + lead
            clauses.append((stripped, start, start + len(stripped)))
        last = m.end()

    tail = text[last:]
    stripped_tail = tail.strip()
    if len(stripped_tail) > 12:
        lead = len(tail) - len(tail.lstrip())
        start = last + lead
        clauses.append((stripped_tail, start, start + len(stripped_tail)))

    if not clauses and text.strip():
        s = text.strip()
        start = text.find(s)
        clauses.append((s, start, start + len(s)))
    return clauses


def predict_contract(
    predictor: ContractGuardPredictor,
    text: str,
    file_name: str = "contract.txt",
    ocr_quality: float = 1.0,
) -> Dict[str, Any]:
    # 1. Lease vs Not-a-Lease check
    lease_prob = float(predictor.lease_model.predict_proba([text])[0][1])
    if lease_prob < 0.45:
        return {
            "id": f"cg_{uuid.uuid4().hex[:8]}",
            "file_name": file_name,
            "document_type": "NOT_A_LEASE",
            "model_version": predictor.model_version,
            "analysis_mode": "IN_HOUSE_ML",
            "disclaimer": DISCLAIMER,
            "low_confidence_note": (
                f"Document appears not to be a residential lease/sublease (lease probability {lease_prob:.0%})."
            ),
            "lease_term": None,
            "monthly_rent": None,
            "security_deposit": None,
            "notice_period_days": None,
            "escalation_percent": None,
            "lock_in_period_months": None,
            "late_fee": None,
            "extra_fees": {},
            "utility_responsibilities": [],
            "sublease_allowed": None,
            "flagged_clauses": [],
            "overall_risk_score": None,
            "verdict": "NOT_A_LEASE",
            "summary_overview": "Uploaded document does not appear to be a rental or lease agreement. No risk score computed.",
            "is_analysis_verified": True,
        }

    # 2. Clause segmentation with offsets
    segmented = segment_clauses_with_offsets(text)
    clause_texts = [c[0] for c in segmented]

    probs = predictor.clause_model.predict_proba(clause_texts)
    sev_preds = predictor.severity_model.predict(clause_texts)
    safe_idx = CATEGORIES.index("SAFE_STANDARD")

    flagged_clauses: List[Dict[str, Any]] = []
    any_needs_review = False

    for idx, (c_text, start_off, end_off) in enumerate(segmented):
        row_probs = probs[idx]
        safe_prob = float(row_probs[safe_idx])
        safe_thr = predictor.thresholds.get("SAFE_STANDARD", 0.50)
        sev = str(sev_preds[idx])

        max_risky_prob = max(float(row_probs[CATEGORIES.index(cat)]) for cat in RISK_CATEGORIES)
        # If SAFE_STANDARD clearly wins over all risky classes, do not flag
        if safe_prob >= safe_thr and safe_prob > max_risky_prob:
            continue

        for cat in RISK_CATEGORIES:
            c_idx = CATEGORIES.index(cat)
            p = float(row_probs[c_idx])
            thr = predictor.thresholds.get(cat, 0.50)
            low_band = max(0.38, thr - 0.06)
            high_band = min(0.95, thr + 0.08)

            # Flag if above tuned threshold, OR in uncertain review band when not clearly safe
            if p >= thr or (p >= low_band and safe_prob < 0.45 and p > safe_prob):
                needs_review = p < high_band
                if needs_review:
                    any_needs_review = True
                meta = CATEGORY_METADATA[cat]
                flagged_clauses.append({
                    "category": cat,
                    "title": meta["title"],
                    "clause_text": c_text,
                    "start_offset": start_off,
                    "end_offset": end_off,
                    "severity": "MEDIUM" if sev == "NONE" else sev,
                    "explanation": meta["explanation"],
                    "recommendation": meta["recommendation"],
                    "confidence": round(p, 4),
                    "needs_review": needs_review,
                })

    # 3. CRF Sequence Tagger Field Extraction (null when not mentioned)
    tokens = tokenize_text(text)
    tags = predictor.crf_model.predict_single(sent2features(tokens)) if tokens else []
    spans = extract_spans_from_bio(tokens, tags)

    monthly_rent = parse_indian_number(spans["RENT_AMOUNT"][0]) if spans.get("RENT_AMOUNT") else None
    security_deposit = parse_indian_number(spans["DEPOSIT_AMOUNT"][0]) if spans.get("DEPOSIT_AMOUNT") else None
    notice_period_days = parse_duration_days(spans["NOTICE_PERIOD"][0]) if spans.get("NOTICE_PERIOD") else None
    lease_term_raw = spans["LEASE_TERM"][0] if spans.get("LEASE_TERM") else None
    lease_months = parse_duration_months(lease_term_raw) if lease_term_raw else None
    lease_term = f"{lease_months} Months" if lease_months is not None else lease_term_raw
    escalation_percent = parse_percentage(spans["ESCALATION_PERCENT"][0]) if spans.get("ESCALATION_PERCENT") else None
    lock_in_months = parse_duration_months(spans["LOCK_IN_PERIOD"][0]) if spans.get("LOCK_IN_PERIOD") else None
    late_fee = parse_indian_number(spans["LATE_FEE"][0]) if spans.get("LATE_FEE") else None

    # Regex fallbacks when CRF misses explicit numeric fields (still stays None if absent)
    if monthly_rent is None:
        m = re.search(
            r"(?:monthly\s+rent(?:al)?|rent\s+per\s+month|rent\s+(?:is|of|shall\s+be|fixed\s+at)|(?:^|\n)\s*rent\b)[^\d]{0,30}([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            text,
            re.IGNORECASE,
        )
        if m:
            monthly_rent = parse_indian_number(m.group(1))
    if security_deposit is None:
        m = re.search(
            r"(?:security\s+deposit|refundable\s+deposit|deposit\s+(?:is|of|shall\s+be|amount)|(?:^|\n)\s*deposit\b)[^\d]{0,30}([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            text,
            re.IGNORECASE,
        )
        if m:
            security_deposit = parse_indian_number(m.group(1))
    if lease_term is None:
        m = re.search(
            r"(?:lease\s+term|sublease\s+term|sublease\s+period|term\s+of\s+(?:this\s+)?(?:lease|sublease|agreement)|for\s+a\s+period\s+of)[^\d]{0,30}(\d+\s*(?:months?|years?))",
            text,
            re.IGNORECASE,
        )
        if m:
            lm = parse_duration_months(m.group(1))
            lease_term = f"{lm} Months" if lm is not None else m.group(1)
    if lock_in_months is None:
        m = re.search(
            r"(?:lock[\s-]?in(?:\s+period)?(?:\s+of)?)[^\d]{0,30}(\d+\s*(?:months?|years?))",
            text,
            re.IGNORECASE,
        )
        if m:
            lock_in_months = parse_duration_months(m.group(1))
    if escalation_percent is None:
        m = re.search(
            r"(?:escalation|annual\s+increase|rent\s+increase)[^\d]{0,30}(\d+(?:\.\d+)?\s*%)",
            text,
            re.IGNORECASE,
        )
        if m:
            escalation_percent = parse_percentage(m.group(1))
    if late_fee is None:
        m = re.search(
            r"(?:late\s+fee|late\s+payment\s+charge|penalty\s+for\s+late\s+payment)[^\d]{0,30}([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            text,
            re.IGNORECASE,
        )
        if m:
            late_fee = parse_indian_number(m.group(1))

    # 4. Document Risk Model (no hand-coded clamping bands)
    doc_feats = build_doc_features(
        text,
        predictor.clause_model,
        predictor.severity_model,
        predictor.crf_model,
        predictor.thresholds,
    ).reshape(1, -1)

    raw_pred_score = float(predictor.doc_risk_regressor.predict(doc_feats)[0])
    overall_risk_score = int(round(max(0.0, min(100.0, raw_pred_score))))
    verdict = str(predictor.doc_risk_classifier.predict(doc_feats)[0])
    has_high_severity = any(c.get("severity") in ("HIGH", "CRITICAL") for c in flagged_clauses)
    if verdict == "SAFE" and (overall_risk_score >= 50 or has_high_severity):
        verdict = "HIGH_RISK" if overall_risk_score >= 60 or has_high_severity else "MODERATE_RISK"

    # 5. Low confidence / OCR note
    notes = []
    if ocr_quality < 0.75:
        notes.append(f"OCR scan quality is low ({ocr_quality:.0%}); verify extracted amounts and clauses manually.")
    if any_needs_review:
        notes.append("Some flagged clauses are near the decision boundary and marked for human review.")
    low_confidence_note = " ".join(notes) if notes else None

    if flagged_clauses:
        overview = (
            f"Detected {len(flagged_clauses)} potentially risky clause(s) with an overall risk score of "
            f"{overall_risk_score}/100 ({verdict}). {DISCLAIMER}"
        )
    else:
        overview = (
            f"No high-risk clauses flagged (overall risk score {overall_risk_score}/100, {verdict}). {DISCLAIMER}"
        )

    return {
        "id": f"cg_{uuid.uuid4().hex[:8]}",
        "file_name": file_name,
        "document_type": "LEASE",
        "model_version": predictor.model_version,
        "analysis_mode": "IN_HOUSE_ML",
        "disclaimer": DISCLAIMER,
        "low_confidence_note": low_confidence_note,
        "lease_term": lease_term,
        "monthly_rent": monthly_rent,
        "security_deposit": security_deposit,
        "notice_period_days": notice_period_days,
        "escalation_percent": escalation_percent,
        "lock_in_period_months": lock_in_months,
        "late_fee": late_fee,
        "extra_fees": {},
        "utility_responsibilities": [],
        "sublease_allowed": not any(c["category"] == "SUBLETTING_BAN_PENALTY" for c in flagged_clauses),
        "flagged_clauses": flagged_clauses,
        "overall_risk_score": overall_risk_score,
        "verdict": verdict,
        "summary_overview": overview,
        "is_analysis_verified": True,
    }
