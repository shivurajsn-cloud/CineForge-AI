import httpx
import pytest
from fastapi import HTTPException
from video_delivery import deliver_video
import video_delivery as v

def test_missing(monkeypatch):
    monkeypatch.setattr(v, "video_outputs", lambda job: {"videos": []})
    with pytest.raises(HTTPException) as exc:
        deliver_video("job1", 0)
    assert exc.value.status_code == 404

def test_delivery(monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "http://localhost:8188")
    monkeypatch.setattr(v, "video_outputs", lambda job: {"videos": [{"filename": "clip.mp4", "subfolder": "", "type": "output"}]})
    original = httpx.Client
    def handler(request):
        assert request.url.path == "/view"
        assert request.url.params["filename"] == "clip.mp4"
        return httpx.Response(200, content=b"test")
    monkeypatch.setattr(v.httpx, "Client", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    response = deliver_video("job1", 0, True)
    assert response.media_type == "video/mp4"
    assert response.headers["content-length"] == "4"
    assert response.headers["content-disposition"].startswith("attachment")
    import asyncio
    async def consume():
        return b"".join([chunk async for chunk in response.body_iterator])
    assert asyncio.run(consume()) == b"test"
