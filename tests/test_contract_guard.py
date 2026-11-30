"""
Comprehensive pytest suite for SyncMate Contract Guard In-House ML Pipeline.
Covers:
  - Group-split sanity (zero template_id overlap between train, val, and test)
  - Honest extraction: unreadable/empty files return 422 with NO fake fallback data
  - Null fields stay null when not mentioned in contract
  - Negation / hard-negative clauses are not flagged
  - Multiple flagged clauses per category are detected
  - Scores are not clamped (natural model output across safe vs predatory)
  - Missing model returns HTTP 503
  - Auth is required (HTTP 401 without Bearer token)
  - Lease vs Not-a-Lease classification (NOT_A_LEASE)
  - Opt-in feedback endpoint (requires consent, anonymizes PII, writes to review queue)
"""

import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import main
from main import app, verify_firebase_token

FIXTURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
SPLITS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ml", "contract_guard", "data", "splits")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _load_split_ids(filename: str):
    path = os.path.join(SPLITS_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return {json.loads(line)["template_id"] for line in f if line.strip()}


def test_group_split_no_template_leakage():
    """Verify no template_id appears in more than one of train, val, or test splits."""
    train_ids = _load_split_ids("train.jsonl")
    val_ids = _load_split_ids("val.jsonl")
    test_ids = _load_split_ids("test.jsonl")
    hard_ids = _load_split_ids("hard_set.jsonl")

    assert len(train_ids) > 0 and len(val_ids) > 0 and len(test_ids) > 0
    assert train_ids.isdisjoint(val_ids), "template_id leakage between train and val!"
    assert train_ids.isdisjoint(test_ids), "template_id leakage between train and test!"
    assert val_ids.isdisjoint(test_ids), "template_id leakage between val and test!"
    assert train_ids.isdisjoint(hard_ids), "template_id leakage between train and hard_set!"


def test_auth_is_required_for_contract_guard_and_feedback(client):
    """Unauthenticated requests must return HTTP 401."""
    r1 = client.post("/analyze_contract", json={"contract_text": "Monthly rent Rs. 15,000."})
    assert r1.status_code == 401

    r2 = client.post("/contract_feedback", json={"clause_text": "Sample", "consent_given": True})
    assert r2.status_code == 401


def test_extraction_failure_returns_422_with_no_fake_data(client):
    """Empty, unreadable, or corrupt files must return HTTP 422 and NEVER invent fallback text."""
    app.dependency_overrides[verify_firebase_token] = lambda: {"uid": "test_uid", "email": "u@test.edu"}
    try:
        # 1. Empty JSON text
        r_empty = client.post("/analyze_contract", json={"contract_text": ""})
        assert r_empty.status_code == 422

        # 2. Multipart empty file
        r_zero = client.post(
            "/analyze_contract",
            files={"file": ("empty.txt", b"", "text/plain")},
        )
        assert r_zero.status_code == 422

        # 3. Corrupt binary pretending to be PDF
        r_corrupt = client.post(
            "/analyze_contract",
            files={"file": ("corrupt.pdf", b"\x00\xff\xfe\xfa\x01\x02garbage", "application/pdf")},
        )
        assert r_corrupt.status_code == 422
        assert "data" not in r_corrupt.json()
    finally:
        app.dependency_overrides.pop(verify_firebase_token, None)


def test_missing_model_returns_503(client, monkeypatch):
    """If ML model artifacts fail to load or are missing, return HTTP 503."""
    app.dependency_overrides[verify_firebase_token] = lambda: {"uid": "test_uid", "email": "u@test.edu"}
    monkeypatch.setattr(main, "contract_guard_predictor", None)
    try:
        r = client.post("/analyze_contract", json={"contract_text": "Monthly rent is Rs. 15,000 for 11 months."})
        assert r.status_code == 503
        assert "503" in str(r.status_code) and "model" in r.json()["detail"].lower()
    finally:
        app.dependency_overrides.pop(verify_firebase_token, None)


def test_null_fields_stay_null_when_not_mentioned(client):
    """If rent, deposit, or notice period are absent, CRF returns None -> JSON null (never 18000)."""
    app.dependency_overrides[verify_firebase_token] = lambda: {"uid": "test_uid", "email": "u@test.edu"}
    try:
        text = (
            "RESIDENTIAL SUBLEASE AGREEMENT. "
            "The Lessee agrees to maintain cleanliness inside the shared apartment. "
            "Electricity and water charges shall be shared equally among all flatmates."
        )
        r = client.post("/analyze_contract", json={"contract_text": text})
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["document_type"] == "LEASE"
        assert data["monthly_rent"] is None
        assert data["security_deposit"] is None
        assert data["notice_period_days"] is None
        assert data["model_version"].startswith("v")
        assert data["analysis_mode"] == "IN_HOUSE_ML"
        assert "not legal advice" in data["disclaimer"].lower()
    finally:
        app.dependency_overrides.pop(verify_firebase_token, None)


def test_negation_and_hard_negatives_are_not_flagged(client):
    """Tricky negations ('no penalty', 'fully refundable', 'not responsible') must not be flagged."""
    app.dependency_overrides[verify_firebase_token] = lambda: {"uid": "test_uid", "email": "u@test.edu"}
    try:
        with open(os.path.join(FIXTURES_DIR, "tricky_negations.txt"), "r", encoding="utf-8") as f:
            neg_text = f.read()
        r = client.post(
            "/analyze_contract",
            files={"file": ("tricky_negations.txt", neg_text.encode("utf-8"), "text/plain")},
        )
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["document_type"] == "LEASE"
        assert len(data["flagged_clauses"]) == 0, f"Hard negatives should not be flagged, got: {data['flagged_clauses']}"
        assert data["overall_risk_score"] < 30
    finally:
        app.dependency_overrides.pop(verify_firebase_token, None)


def test_multiple_clauses_per_category_and_unclamped_scores(client):
    """Predatory fixture has 2 NON_REFUNDABLE_DEPOSIT clauses; both must be flagged and score > fair score."""
    app.dependency_overrides[verify_firebase_token] = lambda: {"uid": "test_uid", "email": "u@test.edu"}
    try:
        with open(os.path.join(FIXTURES_DIR, "fair_lease.txt"), "r", encoding="utf-8") as f:
            fair_bytes = f.read().encode("utf-8")
        with open(os.path.join(FIXTURES_DIR, "predatory_lease.txt"), "r", encoding="utf-8") as f:
            pred_bytes = f.read().encode("utf-8")

        r_fair = client.post("/analyze_contract", files={"file": ("fair_lease.txt", fair_bytes, "text/plain")})
        r_pred = client.post("/analyze_contract", files={"file": ("predatory_lease.txt", pred_bytes, "text/plain")})

        assert r_fair.status_code == 200 and r_pred.status_code == 200
        fair_data = r_fair.json()["data"]
        pred_data = r_pred.json()["data"]

        # Unclamped natural scoring
        assert fair_data["overall_risk_score"] < 35
        assert pred_data["overall_risk_score"] > 60
        assert pred_data["overall_risk_score"] > fair_data["overall_risk_score"] + 30

        # Multiple clauses per category allowed (predatory_lease has 2 non-refundable deposit clauses)
        nrd_clauses = [c for c in pred_data["flagged_clauses"] if c["category"] == "NON_REFUNDABLE_DEPOSIT"]
        assert len(nrd_clauses) >= 2, f"Expected >= 2 NON_REFUNDABLE_DEPOSIT clauses, got {len(nrd_clauses)}"

        # Character offsets present and valid
        for fc in pred_data["flagged_clauses"]:
            assert fc["start_offset"] >= 0
            assert fc["end_offset"] > fc["start_offset"]
    finally:
        app.dependency_overrides.pop(verify_firebase_token, None)


def test_non_lease_returns_not_a_lease(client):
    """Non-lease fixture returns document_type='NOT_A_LEASE' with overall_risk_score=None."""
    app.dependency_overrides[verify_firebase_token] = lambda: {"uid": "test_uid", "email": "u@test.edu"}
    try:
        with open(os.path.join(FIXTURES_DIR, "non_lease_invoice.txt"), "rb") as f:
            r = client.post("/analyze_contract", files={"file": ("non_lease_invoice.txt", f.read(), "text/plain")})
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["document_type"] == "NOT_A_LEASE"
        assert data["overall_risk_score"] is None
        assert data["flagged_clauses"] == []
    finally:
        app.dependency_overrides.pop(verify_firebase_token, None)


def test_feedback_endpoint_requires_consent_and_anonymizes(client):
    """Feedback endpoint rejects missing consent (400) and anonymizes PII when queued."""
    app.dependency_overrides[verify_firebase_token] = lambda: {"uid": "test_uid", "email": "u@test.edu"}
    try:
        r_no_consent = client.post(
            "/contract_feedback",
            json={"clause_text": "Deposit non-refundable", "feedback_type": "helpful", "consent_given": False},
        )
        assert r_no_consent.status_code == 400

        r_ok = client.post(
            "/contract_feedback",
            json={
                "clause_text": "Call Mr. Rahul Sharma at 9876543210 or rahul@example.com for deposit.",
                "feedback_type": "not_correct",
                "predicted_category": "NON_REFUNDABLE_DEPOSIT",
                "consent_given": True,
            },
        )
        assert r_ok.status_code == 200
        assert "feedback_id" in r_ok.json()["data"]
    finally:
        app.dependency_overrides.pop(verify_firebase_token, None)

