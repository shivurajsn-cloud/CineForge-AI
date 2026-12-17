import importlib
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
import generation_queue as queue

backend = importlib.import_module("app")
client = TestClient(backend.app)

def test_preview_without_gpu(monkeypatch):
    probe = Mock(side_effect=AssertionError("GPU must not be probed"))
    monkeypatch.setattr(backend, "fallback_plan", probe)
    response = client.post("/api/prompt/preview", json={"prompt": "Palace", "style": "realistic"})
    assert response.status_code == 200
    data = response.json()
    assert "photorealistic" in data["prompt"]
    assert "flickering" in data["negative_prompt"]
    assert data["generation_started"] is False
    probe.assert_not_called()

@pytest.mark.parametrize("body", [{"prompt": " ", "style": "realistic"}, {"prompt": "x", "style": "unknown"}, {"prompt": "x"*4000, "style": "realistic"}])
def test_invalid_preview(body):
    assert client.post("/api/prompt/preview", json=body).status_code == 422

def test_style_dispatch(monkeypatch):
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "local_candidate"})
    submit = Mock(return_value={"status": "queued", "job_id": "test"})
    monkeypatch.setattr(backend, "submit_generation", submit)
    response = client.post("/api/generate", json={"model": "wan-2.1", "prompt": "Palace", "mode": "fast", "style": "cinematic"})
    assert response.json()["status"] == "queued"
    submit.assert_called_once_with("wan-2.1", "Palace", "fast", style="cinematic")

def test_style_guard(monkeypatch):
    submit = Mock()
    monkeypatch.setattr(backend, "submit_generation", submit)
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "waiting"})
    assert client.post("/api/generate", json={"model": "wan-2.1", "prompt": "Palace", "style": "realistic"}).json()["status"] == "waiting"
    monkeypatch.setattr(backend, "fallback_plan", lambda: {"status": "local_candidate"})
    assert client.post("/api/generate", json={"model": "auto", "prompt": "Palace", "style": "realistic"}).json()["status"] == "style_not_supported"
    assert client.post("/api/gpu/fallback", json={"model": "auto", "prompt": "Palace", "style": "realistic"}).json()["status"] == "style_not_supported"
    submit.assert_not_called()

@pytest.mark.parametrize("style", ["original", "realistic", "cinematic"])
def test_workflow_payload(monkeypatch, style):
    monkeypatch.setenv("COMFYUI_URL", "http://127.0.0.1:8188")
    response = Mock()
    response.json.return_value = {"prompt_id": "test"}
    post = Mock(return_value=response)
    monkeypatch.setattr(queue.httpx, "post", post)
    assert queue.submit_generation("wan-2.1", "Palace", "fast", style=style)["status"] == "queued"
    graph = post.call_args.kwargs["json"]["prompt"]
    preview = client.post("/api/prompt/preview", json={"prompt": "Palace", "style": style}).json()
    assert graph["4"]["inputs"]["text"] == preview["prompt"]
    assert graph["5"]["inputs"]["text"] == preview["negative_prompt"]
    assert graph["8"]["inputs"]["steps"] == 12

def test_studio_style_wiring():
    html = client.get("/studio").text
    assert 'id="style" disabled' in html
    assert 'id="preview-prompt" disabled' in html
    assert "/api/prompt/preview" in html
    assert "style:el('style').value" in html
    assert "el('prompt-preview').textContent" in html
