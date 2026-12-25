import asyncio
import httpx
import pytest
from fastapi import FastAPI
import app as studio
import offline_video_launcher as launcher

@pytest.mark.parametrize("case,expected",[
    ("approval","APPROVAL_REQUIRED"),
    ("busy","PREVIEW_PORT_OCCUPIED"),
    ("attached","PREVIEW_ALREADY_ATTACHED"),
    ("cpu","CPU_PREVIEW_ONLY"),
    ("failed","GENERATION_FAILED"),
    ("unverified","VIDEO_OUTPUT_REVIEW_REQUIRED"),
    ("exception","GENERATION_OUTCOME_UNKNOWN"),
    ("malformed","GENERATION_OUTCOME_UNKNOWN"),
    ("attach_error","PREVIEW_ATTACHMENT_REVIEW_REQUIRED"),
    ("success","PREVIEW_PREPARED"),
])
def test_prepare(monkeypatch,case,expected):
    application=FastAPI()
    application.state.verified_video_preview_attached=case=="attached"
    monkeypatch.setattr(studio,"app",application)
    monkeypatch.setattr(launcher,"port_available",lambda:case!="busy")
    calls=[]
    def generate(prompt,*,approved):
        assert approved is True
        assert prompt=="test"
        calls.append("generate")
        if case=="exception": raise RuntimeError()
        if case=="malformed": return None
        return {"status":{"cpu":"CPU_PREVIEW_ONLY","failed":"GENERATION_FAILED"}.get(case,"VIDEO_OUTPUT_VERIFIED"),
                "verified":case in ("success","attach_error")}
    def attach(target,execution,*,approved):
        assert target is application and approved is True and execution["verified"] is True
        calls.append("attach")
        if case=="attach_error": raise ValueError()
    monkeypatch.setattr(launcher,"run_offline_generation",generate)
    monkeypatch.setattr(studio,"attach_verified_video_preview",attach)
    report,prepared=launcher.prepare_application("test",approved=case!="approval")
    assert report["status"]==expected
    assert report["preview_ready"] is False
    assert report["automatic_retry"] is False
    assert (prepared is not None)==(case=="success")
    assert calls==([] if case in ("approval","busy","attached") else
                   ["generate","attach"] if case in ("success","attach_error") else ["generate"])

@pytest.mark.parametrize("method,path,remote,status",[
    ("GET","/studio",False,200),
    ("GET","/verified-preview/",False,200),
    ("GET","/verified-preview/video",False,200),
    ("GET","/api/backend/verified-preview",False,200),
    ("GET","/docs",False,403),
    ("POST","/api/generate",False,405),
    ("GET","/studio",True,403),
])
def test_guard(method,path,remote,status):
    application=FastAPI()
    async def endpoint(): return {"ok":True}
    for route in launcher.ALLOWED:
        application.add_api_route(route,endpoint,methods=["GET"])
    async def run():
        transport=httpx.ASGITransport(app=launcher.guard(application),
            client=("192.0.2.1" if remote else "127.0.0.1",12345))
        async with httpx.AsyncClient(transport=transport,base_url="http://127.0.0.1") as client:
            assert (await client.request(method,path)).status_code==status
    asyncio.run(run())
