import pytest
from fastapi.testclient import TestClient
import app as api
import wan_i2v_plan as plan

@pytest.mark.parametrize("gpu,status,reason", [
    ({"status":"unreachable"}, "waiting", "engine_unavailable"),
    ({"status":"connected","mode":"low_vram","free_gib":10}, "blocked", "experimental_memory_gate"),
    ({"status":"connected","mode":"high_vram","free_gib":23}, "blocked", "experimental_memory_gate"),
])
def test_gpu_gate(monkeypatch, gpu, status, reason):
    monkeypatch.setattr(plan, "gpu_plan", lambda: gpu)
    monkeypatch.setattr(plan, "available_nodes", lambda: pytest.fail("Unexpected node probe"))
    result = plan.wan_i2v_readiness()
    assert result["status"] == status
    assert result["reason"] == reason
    assert result["generation_enabled"] is False

@pytest.mark.parametrize("inventory,status", [
    ({"status":"unreachable"}, "waiting"),
    ({"status":"connected","nodes":[]}, "missing_nodes"),
    ({"status":"connected","nodes":sorted(plan.REQUIRED_NODES)}, "nodes_available"),
])
def test_node_inventory(monkeypatch, inventory, status):
    monkeypatch.setattr(plan, "gpu_plan", lambda: {"status":"connected","mode":"high_vram","free_gib":24})
    monkeypatch.setattr(plan, "available_nodes", lambda: inventory)
    result = plan.wan_i2v_readiness()
    assert result["status"] == status
    for flag in ("generation_enabled","weights_verified","workflow_verified","memory_safety_verified","download_started","paid_api_enabled"):
        assert result[flag] is False
    if status == "missing_nodes":
        assert result["missing_nodes"] == sorted(plan.REQUIRED_NODES)

def test_api_guard(monkeypatch):
    monkeypatch.setattr(api, "fallback_plan", lambda: {"status":"waiting"})
    monkeypatch.setattr(api, "wan_i2v_readiness", lambda: pytest.fail("Unexpected readiness probe"))
    response = TestClient(api.app).get("/api/image-to-video/wan/readiness")
    assert response.status_code == 200
    assert response.json()["reason"] == "local_runtime_unavailable"
    assert response.json()["generation_enabled"] is False

def test_api_allowed(monkeypatch):
    monkeypatch.setattr(api, "fallback_plan", lambda: {"status":"local_candidate"})
    monkeypatch.setattr(api, "wan_i2v_readiness", lambda: {"status":"nodes_available","generation_enabled":False})
    response = TestClient(api.app).get("/api/image-to-video/wan/readiness")
    assert response.status_code == 200
    assert response.json() == {"status":"nodes_available","generation_enabled":False}
