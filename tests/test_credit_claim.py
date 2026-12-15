from fastapi.testclient import TestClient
from app import app
from credit_collector import PROVIDERS

def test_claim_preflight(monkeypatch):
    client = TestClient(app)
    for provider in PROVIDERS:
        monkeypatch.setenv("CINEFORGE_" + provider.upper() + "_API_KEY", "dummy")
        result = client.get("/api/credits/claim-preflight/" + provider).json()
        assert result["credential_configured"]
        assert not result["allowed"]
        assert not result["request_sent"]
        assert not result["zero_cost_verified"]
    assert client.get("/api/credits/claim-preflight/unknown").json()["status"] == "invalid_provider"
