from fastapi.testclient import TestClient
import app as module

client = TestClient(module.app)

def test_modes():
    data = client.get("/api/generation/modes").json()
    assert {m["id"] for m in data["modes"]} == {"fast", "balanced", "quality"}

def test_dispatch(monkeypatch):
    monkeypatch.setattr(module, "fallback_plan", lambda: {"status": "local_candidate"})
    monkeypatch.setattr(module, "submit_generation", lambda model, prompt, mode: {"status": "queued", "mode": mode})
    assert client.post("/api/generate", json={"model": "wan-2.1", "prompt": "test", "mode": "fast"}).json() == {"status": "queued", "mode": "fast"}
    assert client.post("/api/generate", json={"model": "auto", "prompt": "test", "mode": "fast"}).json()["status"] == "mode_not_supported"
    assert client.post("/api/generate", json={"model": "wan-2.1", "prompt": "test", "mode": "unknown"}).status_code == 422

def test_guard(monkeypatch):
    monkeypatch.setattr(module, "fallback_plan", lambda: {"status": "waiting"})
    def forbidden(*args):
        raise AssertionError("Unexpected dispatch")
    monkeypatch.setattr(module, "submit_generation", forbidden)
    assert client.post("/api/generate", json={"model": "wan-2.1", "prompt": "test", "mode": "quality"}).json()["status"] == "waiting"
