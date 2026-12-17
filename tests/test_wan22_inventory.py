import pytest
from fastapi.testclient import TestClient
import app as backend
from wan22_inventory import model_inventory, LOADERS
from wan22_weights import wan22_weights_plan

def inventory(modern=False):
    data = {}
    for e in wan22_weights_plan()["files"]:
        node, field = LOADERS[e["folder"]]
        choices = [e["filename"]]
        spec = ["COMBO", {"options": choices}] if modern else [choices]
        data[node] = {"input": {"required": {field: spec}}}
    return {"status": "connected", "data": data}

@pytest.mark.parametrize("modern", [False, True])
def test_available(modern):
    result = model_inventory(inventory(modern))
    assert result["status"] == "advertised_files_available"
    assert len(result["available"]) == 3
    assert not result["weights_verified"]
    assert not result["generation_enabled"]

def test_missing():
    response = inventory()
    response["data"]["VAELoader"]["input"]["required"]["vae_name"] = [[]]
    result = model_inventory(response)
    assert result["status"] == "missing_files"
    assert len(result["missing"]) == 1

@pytest.mark.parametrize("response", [None, {}, {"status": "connected", "data": {"VAELoader": {"input": []}}}])
def test_unknown(response):
    result = model_inventory(response)
    assert result["status"] == "inventory_incomplete"
    assert len(result["unknown"]) == 3

def test_offline_api(monkeypatch):
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "waiting"})
    monkeypatch.setattr(backend, "fetch_engine", lambda *a: pytest.fail("unexpected network"))
    result = TestClient(backend.app).get("/api/image-to-video/wan22/weights")
    assert result.status_code == 200
    assert result.json()["status"] == "waiting"

def test_connected_api(monkeypatch):
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "local_candidate"})
    def fetch(path):
        assert path == "/object_info"
        return inventory()
    monkeypatch.setattr(backend, "fetch_engine", fetch)
    response = TestClient(backend.app).get("/api/image-to-video/wan22/weights")
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "advertised_files_available"
    for flag in ("weights_verified", "generation_enabled", "download_started", "paid_api_enabled"):
        assert result[flag] is False
