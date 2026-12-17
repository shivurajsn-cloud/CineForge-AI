import pytest
from fastapi.testclient import TestClient
import app as api
from ltx_readiness import ltx_workflow_readiness

WORKFLOW = {"1": {"class_type": "LTXVConditioning", "inputs": {}},
            "2": {"class_type": "KSampler", "inputs": {}}}

@pytest.mark.parametrize("workflow,status", [
    (None, "workflow_not_available"), ({}, "invalid_workflow"),
    ({"1": {"class_type": "LTXVConditioning"}}, "invalid_workflow"),
    ({"1": {"class_type": "KSampler", "inputs": {}}}, "ltx_nodes_not_identified"),
])
def test_invalid_workflow(workflow, status):
    result = ltx_workflow_readiness(workflow)
    assert result["status"] == status
    assert result["structure_valid"] is False

@pytest.mark.parametrize("inventory,status,missing", [
    (None, "node_inventory_unavailable", []),
    ({"status": "connected", "nodes": [None]}, "node_inventory_unavailable", []),
    ({"status": "connected", "nodes": ["KSampler"]}, "missing_nodes", ["LTXVConditioning"]),
    ({"status": "connected", "nodes": ["KSampler", "LTXVConditioning"]}, "nodes_available", []),
])
def test_inventory(inventory, status, missing):
    result = ltx_workflow_readiness(WORKFLOW, inventory)
    assert result["status"] == status
    assert result["missing_nodes"] == missing
    for flag in ("generation_enabled", "workflow_verified", "weights_verified",
                 "t4_verified", "download_started", "paid_api_enabled"):
        assert result[flag] is False

def forbidden():
    raise AssertionError("Unexpected runtime probe")

def test_api_missing_workflow(monkeypatch):
    monkeypatch.setattr(api, "load_workflow", lambda model: None)
    monkeypatch.setattr(api, "fallback_plan", forbidden)
    assert TestClient(api.app).get("/api/image-to-video/ltx/readiness").json()["status"] == "workflow_not_available"

def test_api_guard(monkeypatch):
    monkeypatch.setattr(api, "load_workflow", lambda model: WORKFLOW)
    monkeypatch.setattr(api, "fallback_plan", lambda: {"status": "waiting"})
    monkeypatch.setattr(api, "available_nodes", forbidden)
    result = TestClient(api.app).get("/api/image-to-video/ltx/readiness").json()
    assert result["status"] == "waiting"
    assert result["generation_enabled"] is False

def test_api_inventory(monkeypatch):
    monkeypatch.setattr(api, "load_workflow", lambda model: WORKFLOW)
    monkeypatch.setattr(api, "fallback_plan", lambda: {"status": "local_candidate"})
    monkeypatch.setattr(api, "available_nodes", lambda: {"status": "connected", "nodes": ["KSampler", "LTXVConditioning"]})
    response = TestClient(api.app).get("/api/image-to-video/ltx/readiness")
    assert response.status_code == 200
    assert response.json()["status"] == "nodes_available"
    assert response.json()["generation_enabled"] is False
