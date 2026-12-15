from fastapi.testclient import TestClient
from app import app

def test_credentials(monkeypatch):
    monkeypatch.setenv("CINEFORGE_PIXVERSE_API_KEY", "dummy-test-secret")
    response = TestClient(app).get("/api/credits/accounts")
    assert response.status_code == 200
    assert "dummy-test-secret" not in response.text
    providers = {p["id"]: p for p in response.json()["providers"]}
    assert providers["pixverse"]["credential_configured"] is True
    assert all(not p["authenticated"] and not p["claim_enabled"] for p in providers.values())
