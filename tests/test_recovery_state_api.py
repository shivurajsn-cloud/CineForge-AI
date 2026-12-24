from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from runtime_status_api import router

def test_recovery_state_route():
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    states = [
        {"status": "CPU_PREVIEW_ONLY", "real_generation_enabled": False},
        {"status": "GPU_RECOVERY_REQUIRED", "real_generation_enabled": False},
    ]
    with patch("runtime_status_api.discover_state", side_effect=states) as probe:
        for state in states:
            response = client.get("/api/runtime/recovery-state")
            assert response.status_code == 200
            assert response.headers["cache-control"] == "no-store"
            assert response.json() == state
        assert probe.call_count == 2
        assert client.post("/api/runtime/recovery-state").status_code == 405
        assert probe.call_count == 2

def test_existing_runtime_route():
    app = FastAPI()
    app.include_router(router)
    with patch("runtime_status_api.plan_recovery", return_value={"status":"CPU_PREVIEW_ONLY"}):
        response = TestClient(app).get("/api/runtime/status")
        assert response.status_code == 200
        assert response.json()["status"] == "CPU_PREVIEW_ONLY"
