from fastapi.testclient import TestClient
from app import app

def test_credit_registry():
    response = TestClient(app).get("/api/credits/status")
    assert response.status_code == 200
    data = response.json()
    assert data["paid_usage_enabled"] is False
    assert data["collection_enabled"] is False
    assert len(data["providers"]) == 6
    for provider in data["providers"]:
        assert provider["balance"] is None
        assert provider["claimable"] is None
        assert provider["automatic_claim_supported"] is False
