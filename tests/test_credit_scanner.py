from fastapi.testclient import TestClient
from app import app

def test_scan():
    response = TestClient(app).get("/api/credits/scan")
    assert response.status_code == 200
    data = response.json()
    assert not data["live_checked"] and not data["scheduled"]
    providers = {p["id"]: p for p in data["providers"]}
    assert providers["pixverse"]["action"] == "check_manual_login_offer"
    assert providers["kling"]["action"] == "verify_provider_policy"
    assert all(p["claimable"] is None and p["collected"] is None for p in providers.values())
