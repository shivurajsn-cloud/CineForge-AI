import httpx
from comfy_client import connection_status

def test_not_configured(monkeypatch):
    monkeypatch.delenv("COMFYUI_URL", raising=False)
    assert connection_status() == {"status": "not_configured"}

def test_connected(monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "http://localhost:8188")
    def fake_get(url, **kwargs):
        assert url == "http://localhost:8188/system_stats"
        return httpx.Response(200, json={"system": {}}, request=httpx.Request("GET", url))
    monkeypatch.setattr(httpx, "get", fake_get)
    assert connection_status() == {"status": "connected"}

def test_unreachable(monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "http://localhost:8188")
    def fake_get(*args, **kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(httpx, "get", fake_get)
    assert connection_status() == {"status": "unreachable"}
