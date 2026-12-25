import asyncio
import httpx
import pytest
import controlled_video_preview as module

@pytest.fixture
def output(tmp_path,monkeypatch):
    monkeypatch.setattr(module,"SANDBOX",tmp_path)
    path=tmp_path/"workspace"/"ComfyUI"/"output"/"video"/"CineForge_Wan22_00001_.mp4"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"0123456789")
    return path,{"status":"VIDEO_OUTPUT_VERIFIED","verified":True,"path":str(path),"size_bytes":10}

@pytest.mark.parametrize("fault",["approval","unverified","size","outside","symlink"])
def test_preview_rejects_invalid_output(output,tmp_path,fault):
    path,report=output
    if fault=="unverified": report["verified"]=False
    if fault=="size": report["size_bytes"]=11
    if fault=="outside": report["path"]=str(tmp_path/"other.mp4")
    if fault=="symlink":
        target=tmp_path/"other.mp4"
        target.write_bytes(b"0123456789")
        path.unlink()
        path.symlink_to(target)
    with pytest.raises((ValueError,PermissionError,OSError)):
        module.create_video_preview(report,approved=fault!="approval")

@pytest.mark.parametrize("case",["page","video","download","range","open_range","invalid_range","outside_range","remote","host","changed","post"])
def test_preview_http(output,case):
    path,report=output
    app=module.create_video_preview(report,approved=True)
    if case=="changed": path.write_bytes(b"changed")
    async def run():
        transport=httpx.ASGITransport(app=app,client=("192.0.2.1" if case=="remote" else "127.0.0.1",12345))
        async with httpx.AsyncClient(transport=transport,base_url="http://127.0.0.1") as client:
            headers={}
            if case=="host": headers["Host"]="example.com"
            if case in ("range","open_range","invalid_range","outside_range"):
                headers["Range"]={"range":"bytes=2-5","open_range":"bytes=7-",
                    "invalid_range":"bytes=abc","outside_range":"bytes=20-"}[case]
            url="/" if case=="page" else "/video?download=true" if case=="download" else "/video"
            response=await client.request("POST" if case=="post" else "GET",url,headers=headers)
            expected={"range":206,"open_range":206,"invalid_range":416,"outside_range":416,
                      "remote":403,"host":403,"changed":409,"post":405}.get(case,200)
            assert response.status_code==expected
            if case=="page": assert "<video" in response.text
            if case in ("video","download"):
                assert response.content==b"0123456789"
                assert response.headers["content-type"]=="video/mp4"
                assert response.headers["content-disposition"].startswith("attachment" if case=="download" else "inline")
            if case=="range":
                assert response.content==b"2345"
                assert response.headers["content-range"]=="bytes 2-5/10"
            if case=="open_range": assert response.content==b"789"
    asyncio.run(run())
