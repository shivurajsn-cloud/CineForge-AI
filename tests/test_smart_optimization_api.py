import pytest
from fastapi.testclient import TestClient
import app as module
import smart_optimization as opt

client = TestClient(module.app)

@pytest.mark.parametrize("query,expected", [
    ("", "fast"), ("?preference=speed", "fast"),
    ("?preference=balanced", "balanced"), ("?preference=quality", "quality"),
])
def test_recommendation(monkeypatch, query, expected):
    monkeypatch.setattr(module, "fallback_plan", lambda: {"status": "local_candidate"})
    monkeypatch.setattr(opt, "gpu_plan", lambda: {
        "status": "connected", "mode": "high_vram", "free_gib": 28})
    response = client.get("/api/generation/recommend" + query)
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == expected
    assert data["generation_started"] is False
    assert data["memory_safety_verified"] is False

def test_runtime_guard(monkeypatch):
    monkeypatch.setattr(module, "fallback_plan", lambda: {"status": "waiting"})
    def unexpected(*args):
        pytest.fail("Blocked runtime must not invoke recommendation")
    monkeypatch.setattr(module, "recommend_mode", unexpected)
    response = client.get("/api/generation/recommend")
    assert response.status_code == 200
    assert response.json() == {"status": "waiting", "mode": None,
        "generation_started": False, "reason": "local_runtime_unavailable"}

def test_invalid_preference(monkeypatch):
    def unexpected():
        pytest.fail("Invalid preference must not probe runtime")
    monkeypatch.setattr(module, "fallback_plan", unexpected)
    assert client.get("/api/generation/recommend?preference=invalid").status_code == 422
