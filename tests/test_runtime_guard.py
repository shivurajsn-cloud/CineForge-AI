import app as a
from fastapi.testclient import TestClient

def test_runtime_guard(monkeypatch):
    monkeypatch.delenv("CINEFORGE_FREE_RUNTIME_CONFIRMED", raising=False)
    def forbidden(*args):
        raise AssertionError("Generation must not dispatch")
    monkeypatch.setattr(a, "submit_generation", forbidden)
    monkeypatch.setattr(a, "auto_generate", forbidden)
    client = TestClient(a.app)
    for model in ("auto", "wan-2.1", "wan-2.2", "framepack", "ltx-video"):
        result = client.post("/api/generate", json={"model": model, "prompt": "test"}).json()
        assert result["status"] == "waiting"
        assert result["reason"] == "free_local_runtime_not_confirmed"
    assert not a.engine_request_lock.locked()
