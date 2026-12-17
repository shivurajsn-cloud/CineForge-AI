import pytest
from fastapi.testclient import TestClient
import app as backend

client = TestClient(backend.app)
URL = "/api/image-to-video/wan22/readiness"
FLAGS = ("weights_verified", "memory_safety_verified", "workflow_verified",
         "generation_enabled", "download_started", "paid_api_enabled")

def probe():
    response = client.get(URL)
    assert response.status_code == 200
    result = response.json()
    assert all(result[k] is False for k in FLAGS)
    return result

def test_offline(monkeypatch):
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "waiting"})
    monkeypatch.setattr(backend, "available_nodes", lambda: pytest.fail("unexpected runtime probe"))
    result = probe()
    assert result["reason"] == "local_runtime_unavailable"
    assert result["missing_nodes"] is None

@pytest.fixture
def connected(monkeypatch):
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "local_candidate", "gpu": {"tier": "low_vram"}})

@pytest.mark.parametrize("inventory", [None, {}, {"status": "connected", "nodes": [1]}, {"status": "offline", "nodes": []}])
def test_invalid_inventory(monkeypatch, connected, inventory):
    monkeypatch.setattr(backend, "available_nodes", lambda: inventory)
    assert probe()["reason"] == "node_inventory_unavailable"

def test_missing_nodes(monkeypatch, connected):
    monkeypatch.setattr(backend, "available_nodes", lambda: {"status": "connected", "nodes": []})
    result = probe()
    assert result["status"] == "missing_nodes"
    assert result["missing_nodes"] == result["required_nodes"]
    assert "Wan22ImageToVideoLatent" in result["required_nodes"]
    assert "LoadImage" in result["required_nodes"]

def test_available_nodes_not_generation_ready(monkeypatch, connected):
    monkeypatch.setattr(backend, "available_nodes", lambda: {"status": "connected", "nodes": []})
    required = probe()["required_nodes"]
    monkeypatch.setattr(backend, "available_nodes", lambda: {"status": "connected", "nodes": required})
    result = probe()
    assert result["status"] == "nodes_available"
    assert result["missing_nodes"] == []
    assert result["gpu"] == {"tier": "low_vram"}
    assert len(result["required_files"]) == 3
    assert result["reason"] == "experimental_runtime_not_validated"
