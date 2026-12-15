import httpx
from fastapi.testclient import TestClient
import app
import generation_queue

def test_cpu_generation_flow(monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "http://127.0.0.1:8188")
    monkeypatch.setenv("CINEFORGE_FREE_RUNTIME_CONFIRMED", "1")
    monkeypatch.setattr(generation_queue, "load_workflow", lambda model: {
        "1": {"class_type": "SimulatedNode", "inputs": {"text": "__CINEFORGE_PROMPT__"}}
    })
    calls = []
    def get(url, **kwargs):
        if url.endswith("/system_stats"):
            data = {"devices": [{"name": "Simulated GPU", "type": "cuda", "vram_free": 14 * 1024**3}]}
        elif url.endswith("/history/test-job"):
            data = {"test-job": {"status": {"status_str": "success", "completed": True},
                    "outputs": {"2": {"videos": [{"filename": "test.mp4", "subfolder": "", "type": "output"}]}}}}
        else:
            raise AssertionError(url)
        return httpx.Response(200, json=data, request=httpx.Request("GET", url))
    def post(url, **kwargs):
        assert url == "http://127.0.0.1:8188/prompt"
        assert kwargs["json"]["prompt"]["1"]["inputs"]["text"] == "Ocean scene"
        calls.append(url)
        return httpx.Response(200, json={"prompt_id": "test-job"}, request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "get", get)
    monkeypatch.setattr(httpx, "post", post)
    client = TestClient(app.app)
    result = client.post("/api/generate", json={"model": "wan-2.1", "prompt": "Ocean scene"}).json()
    assert result == {"status": "queued", "job_id": "test-job"}
    assert client.get("/api/comfyui/jobs/test-job").json()["completed"] is True
    assert client.get("/api/comfyui/jobs/test-job/outputs").json()["videos"][0]["filename"] == "test.mp4"
    monkeypatch.delenv("CINEFORGE_FREE_RUNTIME_CONFIRMED")
    assert client.post("/api/generate", json={"model": "wan-2.1", "prompt": "Ocean scene"}).json()["status"] == "waiting"
    assert len(calls) == 1
