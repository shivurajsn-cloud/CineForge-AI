import httpx
import memory_manager as m
import pytest

@pytest.mark.parametrize("queue,expected", [
    ({"queue_running":[],"queue_pending":[]}, "requested"),
    ({"queue_running":[1],"queue_pending":[]}, "busy"),
    ({}, "invalid_queue"),
])
def test_release(monkeypatch, queue, expected):
    monkeypatch.setenv("COMFYUI_URL","http://localhost:8188")
    calls = []
    def handler(request):
        calls.append(request.method)
        return httpx.Response(200, json=queue if request.method=="GET" else {})
    original = httpx.Client
    monkeypatch.setattr(m.httpx,"Client",lambda **kw: original(transport=httpx.MockTransport(handler),**kw))
    assert m.release_memory()["status"] == expected
    assert calls == (["GET","POST"] if expected=="requested" else ["GET"])

def test_offline(monkeypatch):
    monkeypatch.delenv("COMFYUI_URL",raising=False)
    assert m.release_memory()["status"] == "not_configured"
