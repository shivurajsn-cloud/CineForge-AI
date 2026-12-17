import importlib
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
import memory_optimization as memory

backend = importlib.import_module("app")

@pytest.mark.parametrize("tier,free,mode,offload", [
    ("low_vram", 7, "fast", True),
    ("balanced", 16, "balanced", False),
    ("high_vram", 28, "balanced", False),
])
def test_memory_advice(monkeypatch, tier, free, mode, offload):
    monkeypatch.setattr(memory, "gpu_plan", lambda: {"status": "connected", "mode": tier, "free_gib": free})
    result = memory.memory_optimization_plan()
    assert result["status"] == "advisory"
    assert result["launch_mode"] == tier
    assert result["recommended_generation_mode"] == mode
    assert result["cpu_offload_recommended"] is offload
    assert result["release_only_when_idle"] is True
    for key in ("applied", "automatic_retry", "memory_release_requested", "memory_safety_verified"):
        assert result[key] is False

@pytest.mark.parametrize("gpu", [
    {"status": "unreachable"},
    {"status": "connected", "mode": "no_supported_gpu_detected"},
    {"status": "connected", "mode": "low_vram", "free_gib": 0},
])
def test_waiting(monkeypatch, gpu):
    monkeypatch.setattr(memory, "gpu_plan", lambda: gpu)
    result = memory.memory_optimization_plan()
    assert result["status"] == "waiting"
    assert result["launch_mode"] is None
    assert result["applied"] is False

def test_api_guard(monkeypatch):
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "waiting"})
    plan = Mock()
    monkeypatch.setattr(backend, "memory_optimization_plan", plan)
    result = TestClient(backend.app).get("/api/gpu/optimization").json()
    assert result["status"] == "waiting"
    assert result["memory_release_requested"] is False
    plan.assert_not_called()

def test_api_advisory(monkeypatch):
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "local_candidate"})
    advice = {"status": "advisory", "applied": False}
    plan = Mock(return_value=advice)
    monkeypatch.setattr(backend, "memory_optimization_plan", plan)
    assert TestClient(backend.app).get("/api/gpu/optimization").json() == advice
    plan.assert_called_once_with()
