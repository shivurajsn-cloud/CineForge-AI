from pathlib import Path
import importlib
import httpx
import pytest
from fastapi.testclient import TestClient
import hd_delivery as hd

backend = importlib.import_module("app")
URL = "/api/comfyui/jobs/test-job/video/0/hd"

@pytest.fixture
def local(monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "http://127.0.0.1:8188")
    monkeypatch.setenv("CINEFORGE_FREE_RUNTIME_CONFIRMED", "1")
    monkeypatch.setattr(hd, "video_outputs", lambda job: {"videos": [{"filename": "test.mp4", "subfolder": "video", "type": "output"}]})

def test_unconfirmed_runtime(monkeypatch):
    monkeypatch.delenv("CINEFORGE_FREE_RUNTIME_CONFIRMED", raising=False)
    assert TestClient(backend.app).post(URL).status_code == 503

def test_remote_runtime(local, monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "https://example.com")
    assert TestClient(backend.app).post(URL).status_code == 503

def test_missing_video(local):
    assert TestClient(backend.app).post(URL.replace("/0/", "/1/")).status_code == 404
    assert not hd.export_lock.locked()

def test_busy(local):
    with hd.export_lock:
        assert TestClient(backend.app).post(URL).status_code == 409

@pytest.mark.parametrize("failure", [False, True])
def test_download_lifecycle(local, monkeypatch, failure):
    client = TestClient(backend.app)
    original_client = httpx.Client
    def handler(request):
        assert request.url.path == "/view"
        assert request.url.params["filename"] == "test.mp4"
        return httpx.Response(200, content=b"source")
    monkeypatch.setattr(hd.httpx, "Client", lambda **kw: original_client(transport=httpx.MockTransport(handler), **kw))
    paths = []
    def convert(source, target):
        paths.append(source.parent)
        assert source.read_bytes() == b"source"
        if failure:
            raise ValueError("conversion failed")
        target.write_bytes(b"mock-hd")
    monkeypatch.setattr(hd, "export_hd", convert)
    response = client.post(URL)
    assert response.status_code == (502 if failure else 200)
    if not failure:
        assert response.content == b"mock-hd"
        assert "cineforge-720p.mp4" in response.headers["content-disposition"]
    assert paths and not paths[0].exists()
    assert not hd.export_lock.locked()

def test_studio_wiring():
    html = (Path(__file__).resolve().parents[1] / "studio.html").read_text()
    assert "Download 720p HD (CPU upscale)" in html
    assert "fetch(url+'/hd',{method:'POST'" in html
    assert "hd.disabled=true" in html
    assert "finally{hd.disabled=false;}" in html
    assert "URL.revokeObjectURL(objectUrl)" in html
