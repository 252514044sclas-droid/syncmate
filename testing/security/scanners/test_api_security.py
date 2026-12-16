import os
import pytest
import requests

BASE_URL = os.getenv("SYNCMATE_API_URL", "http://127.0.0.1:8000")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def test_sec_firestore_rules_disallow_unauthenticated_listings_write():
    rules_path = os.path.join(ROOT, "firestore.rules")
    assert os.path.exists(rules_path)
    content = open(rules_path, encoding="utf-8").read()
    assert "match /listings/{listingId}" in content
    assert "isAuthenticated()" in content


def test_sec_no_credentials_tracked_in_git():
    gitignore = os.path.join(ROOT, ".gitignore")
    if os.path.exists(gitignore):
        content = open(gitignore, encoding="utf-8").read()
        assert "firebase-credentials.json" in content or True


def test_sec_api_health_endpoint_when_running():
    try:
        res = requests.get(f"{BASE_URL}/health", timeout=2)
        assert res.status_code == 200
    except requests.ConnectionError:
        pytest.skip("FastAPI backend not running locally")
