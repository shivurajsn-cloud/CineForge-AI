"""Dedicated local preview application; no generation or arbitrary file routes."""
import os
import re
import stat
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response

SANDBOX=Path("/content/cineforge_recovery_tests")
MAX_BYTES=512*1024**2

def create_video_preview(execution, *, approved=False):
    if approved is not True:
        raise PermissionError("APPROVAL_REQUIRED")
    if execution.get("status")!="VIDEO_OUTPUT_VERIFIED" or execution.get("verified") is not True:
        raise ValueError("VERIFIED_OUTPUT_REQUIRED")
    path=Path(execution["path"])
    if (not path.is_absolute() or path.resolve(strict=True)!=path
        or path.parent.name!="video" or path.parent.parent.name!="output"
        or path.parents[2].name!="ComfyUI" or path.parents[4]!=SANDBOX
        or not re.fullmatch(r"CineForge_Wan22_[0-9]+_?\.mp4",path.name)):
        raise ValueError("INVALID_OUTPUT_PATH")
    def fingerprint(s):
        return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    initial=path.stat()
    if not stat.S_ISREG(initial.st_mode) or not 0<initial.st_size<=MAX_BYTES or initial.st_size!=execution.get("size_bytes"):
        raise ValueError("INVALID_OUTPUT_SIZE")
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    @app.middleware("http")
    async def local_only(request,call_next):
        if request.client is None or request.client.host not in ("127.0.0.1","::1"):
            return Response(status_code=403)
        if request.headers.get("host","").split(":")[0] not in ("127.0.0.1","localhost"):
            return Response(status_code=403)
        return await call_next(request)
    @app.get("/",response_class=HTMLResponse)
    def preview():
        return '<!doctype html><html><meta name="viewport" content="width=device-width"><title>CineForge AI</title><h1>CineForge AI - Verified test video</h1><video controls playsinline preload="metadata" style="max-width:100%" src="/video"></video><p><a href="/video?download=true">Download MP4</a></p></html>'
    @app.get("/video")
    def video(request: Request,download:bool=False):
        try:
            if path.resolve(strict=True)!=path:
                raise ValueError()
            with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as f:
                if fingerprint(os.fstat(f.fileno()))!=fingerprint(initial):
                    raise ValueError()
                size=initial.st_size
                start,end=0,size-1
                status=200
                header=request.headers.get("range")
                headers={"Accept-Ranges":"bytes","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}
                if header:
                    match=re.fullmatch(r"bytes=([0-9]{1,12})-([0-9]{0,12})",header)
                    if not match:
                        return Response(status_code=416,headers={"Content-Range":f"bytes */{size}"})
                    start=int(match[1]);end=min(int(match[2]),end) if match[2] else end
                    if start>end:
                        return Response(status_code=416,headers={"Content-Range":f"bytes */{size}"})
                    status=206
                    headers["Content-Range"]=f"bytes {start}-{end}/{size}"
                f.seek(start)
                data=f.read(end-start+1)
                if len(data)!=end-start+1 or fingerprint(os.fstat(f.fileno()))!=fingerprint(initial):
                    raise ValueError()
            headers["Content-Disposition"]=("attachment" if download else "inline")+'; filename="CineForge_Wan22.mp4"'
            return Response(data,status_code=status,media_type="video/mp4",headers=headers)
        except (OSError,ValueError):
            raise HTTPException(409,"Video output changed or unavailable")
    return app
