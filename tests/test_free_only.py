from fastapi.testclient import TestClient
import app as module

def test_free_only(monkeypatch):
    def forbidden(*args):
        raise AssertionError("Unexpected generation dispatch")
    monkeypatch.setattr(module, "submit_generation", forbidden)
    monkeypatch.setattr(module, "auto_generate", forbidden)
    client = TestClient(module.app)
    for model in ("runway", "vidu", "pixverse", "magichour", "unknown"):
        result = client.post("/api/generate", json={"model": model, "prompt": "test"}).json()
        assert result["status"] == "blocked"
    policy = client.get("/api/spending-policy").json()
    assert not policy["paid_api_enabled"]
    assert not policy["credit_purchase_enabled"]
    assert not policy["external_generation_enabled"]
    assert not policy["gpu_cost_verified"]
