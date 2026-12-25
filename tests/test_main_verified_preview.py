import asyncio
import re
from urllib.parse import urljoin
import httpx
import pytest
from fastapi import FastAPI
from app import attach_verified_video_preview, verified_preview_status
import controlled_video_preview as preview

@pytest.fixture
def studio(tmp_path,monkeypatch):
    monkeypatch.setattr(preview,"SANDBOX",tmp_path)
    path=tmp_path/"workspace"/"ComfyUI"/"output"/"video"/"CineForge_Wan22_00001_.mp4"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"0123456789")
    application=FastAPI()
    application.add_api_route("/api/backend/verified-preview",verified_preview_status,methods=["GET"])
    return application,{"status":"VIDEO_OUTPUT_VERIFIED","verified":True,"path":str(path),"size_bytes":10}

@pytest.mark.parametrize("case",["approval","invalid","duplicate"])
def test_attachment_protection(studio,case):
    application,report=studio
    if case=="approval":
        with pytest.raises(PermissionError):
            attach_verified_video_preview(application,report)
    elif case=="invalid":
        report["verified"]=False
        with pytest.raises(ValueError):
            attach_verified_video_preview(application,report,approved=True)
    else:
        attach_verified_video_preview(application,report,approved=True)
        with pytest.raises(RuntimeError):
            attach_verified_video_preview(application,report,approved=True)
    assert getattr(application.state,"verified_video_preview_attached",False) is (case=="duplicate")

@pytest.mark.parametrize("case",["absent","ready","page","download","post","remote"])
def test_main_preview_routes(studio,case):
    application,report=studio
    if case!="absent":
        attach_verified_video_preview(application,report,approved=True)
    async def run():
        transport=httpx.ASGITransport(app=application,client=("192.0.2.1" if case=="remote" else "127.0.0.1",12345))
        async with httpx.AsyncClient(transport=transport,base_url="http://127.0.0.1") as client:
            if case in ("absent","ready"):
                response=await client.get("/api/backend/verified-preview")
                assert response.status_code==200
                data=response.json()
                assert data["status"]==("VIDEO_PREVIEW_READY" if case=="ready" else "VIDEO_PREVIEW_NOT_ATTACHED")
                assert data["generation_started"] is False
                assert data["read_only"] is True
                assert data["preview_url"]==("/verified-preview/" if case=="ready" else None)
                if case=="absent":
                    assert (await client.get("/verified-preview/")).status_code==404
            elif case=="page":
                response=await client.get("/verified-preview/")
                assert response.status_code==200
                assert "<video" in response.text
                for attribute in ("src","href"):
                    link=re.search(attribute+r'="([^"]+)"',response.text).group(1)
                    target=urljoin(str(response.url),link)
                    assert target.startswith("http://127.0.0.1/verified-preview/video")
                    media=await client.get(target)
                    assert media.status_code==200
                    assert media.content==b"0123456789"
                    assert media.headers["content-disposition"].startswith("inline" if attribute=="src" else "attachment")
            elif case=="download":
                response=await client.get("/verified-preview/video?download=true")
                assert response.status_code==200
                assert response.content==b"0123456789"
                assert response.headers["content-disposition"].startswith("attachment")
            elif case=="post":
                assert (await client.post("/api/backend/verified-preview")).status_code==405
            else:
                assert (await client.get("/verified-preview/video")).status_code==403
    asyncio.run(run())
