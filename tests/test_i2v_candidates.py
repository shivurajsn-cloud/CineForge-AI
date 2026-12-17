from fastapi.testclient import TestClient
import app as api
from i2v_candidates import image_video_candidates

def test_candidate_catalog():
    result = image_video_candidates()
    assert result["status"] == "research_only"
    assert result["target_gpu"] == "Tesla T4"
    assert {item["model"] for item in result["candidates"]} == {
        "wan-2.2-ti2v-5b", "framepack", "wan-2.1-i2v", "ltx-video"
    }
    assert all(item["t4_verified"] is False for item in result["candidates"])
    for flag in ("generation_enabled", "paid_api_enabled", "download_started"):
        assert result[flag] is False

def test_catalog_isolation():
    first = image_video_candidates()
    first["candidates"].clear()
    assert len(image_video_candidates()["candidates"]) == 4

def test_catalog_api_without_runtime(monkeypatch):
    monkeypatch.delenv("COMFYUI_URL", raising=False)
    monkeypatch.delenv("CINEFORGE_FREE_RUNTIME_CONFIRMED", raising=False)
    def forbidden(*args, **kwargs):
        raise AssertionError("Read-only catalog must not access runtime")
    monkeypatch.setattr(api, "fallback_plan", forbidden)
    monkeypatch.setattr(api, "submit_generation", forbidden)
    monkeypatch.setattr(api, "gpu_plan", forbidden)
    response = TestClient(api.app).get("/api/image-to-video/candidates")
    assert response.status_code == 200
    assert response.json() == image_video_candidates()
