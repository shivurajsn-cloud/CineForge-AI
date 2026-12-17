import importlib
import pytest
from fastapi.testclient import TestClient
from native_hd import native_hd_plan, build_native_hd_workflow
from generation_queue import load_workflow

backend = importlib.import_module("app")
GPU = {"status": "connected", "mode": "high_vram", "free_gib": 24}
URL = "/api/generation/native-hd/eligibility"

@pytest.mark.parametrize("gpu", [{}, {"status": "connected", "mode": "low_vram", "free_gib": 7}, {**GPU, "free_gib": 23.99}, {**GPU, "status": "unreachable"}])
def test_blocked(gpu):
    assert native_hd_plan(gpu)["status"] == "blocked"
    with pytest.raises(ValueError):
        build_native_hd_workflow(load_workflow("wan-2.1"), gpu)

def test_workflow():
    original = load_workflow("wan-2.1")
    result = build_native_hd_workflow(original, GPU)
    nodes = {n["class_type"]: n["inputs"] for n in result.values()}
    latent = nodes["EmptyHunyuanLatentVideo"]
    assert (latent["width"], latent["height"], latent["length"]) == (1280, 720, 17)
    assert nodes["KSampler"]["steps"] == 12
    assert nodes["CreateVideo"]["fps"] == 16
    assert original == load_workflow("wan-2.1")

@pytest.mark.parametrize("plan,expected", [
    ({"status": "waiting"}, "blocked"),
    ({"status": "local_candidate", "gpu": GPU}, "eligible_for_experiment"),
])
def test_api(monkeypatch, plan, expected):
    monkeypatch.setattr(backend, "fallback_plan", lambda: plan)
    result = TestClient(backend.app).get(URL).json()
    assert result["status"] == expected
    assert result["generation_started"] is False
    assert result["memory_safety_verified"] is False
