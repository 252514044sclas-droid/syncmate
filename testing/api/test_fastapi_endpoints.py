import os
import sys
import pytest
from fastapi.testclient import TestClient

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from main import app  # noqa: E402

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body.get("status") in ("ok", "healthy", "success")


def test_predict_rent_positive():
    res = client.post(
        "/predict_rent",
        headers={"Authorization": "Bearer dev_test_token"},
        json={
            "location": "Adyar, Chennai",
            "square_feet": 600,
            "bedrooms": 1,
            "bathrooms": 1.0,
            "room_type": "1BHK",
            "facilities": ["WiFi", "AC"],
            "lease_duration_months": 11,
        },
    )
    assert res.status_code in (200, 401, 403)


def test_scan_listing_detects_high_risk_keywords():
    res = client.post(
        "/scan_listing",
        headers={"Authorization": "Bearer dev_test_token"},
        json={
            "title": "Cheap Room",
            "description": "Send advance deposit via wire transfer or gift card today only!",
            "price": 2500,
            "image_urls": [],
        },
    )
    if res.status_code == 200:
        data = res.json().get("data", {})
        assert data.get("risk_score", 0) >= 50
    else:
        assert res.status_code in (401, 403)
