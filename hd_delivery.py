"""Synchronous, single-export local HD delivery."""
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from hd_export import export_hd
from video_outputs import video_outputs

MAX_BYTES = 256 * 1024 * 1024
export_lock = Lock()

def deliver_hd(job_id, index):
    base = os.getenv("COMFYUI_URL", "").strip().rstrip("/")
    try:
        url = urlsplit(base)
        allowed = (url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1")
                   and not url.username and not url.password and not url.query
                   and not url.fragment and not url.path)
    except ValueError:
        allowed = False
    if not allowed or os.getenv("CINEFORGE_FREE_RUNTIME_CONFIRMED") != "1":
        raise HTTPException(503, "Confirmed local runtime required")
    if not export_lock.acquire(blocking=False):
        raise HTTPException(409, "Another HD export is active")
    temp = None
    handed_off = False
    try:
        videos = video_outputs(job_id).get("videos", [])
        if not 0 <= index < len(videos):
            raise HTTPException(404, "Video unavailable")
        temp = TemporaryDirectory(prefix="cineforge-hd-")
        source = Path(temp.name) / "source.video"
        target = Path(temp.name) / "hd.mp4"
        with httpx.Client(timeout=30, follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", base + "/view", params=videos[index]) as response:
                response.raise_for_status()
                length = int(response.headers.get("content-length", "0"))
                if not 0 < length <= MAX_BYTES:
                    raise ValueError("Unsupported source size")
                received = 0
                with source.open("wb") as file:
                    for chunk in response.iter_bytes():
                        received += len(chunk)
                        if received > length:
                            raise ValueError("Source exceeds declared size")
                        file.write(chunk)
                if received != length:
                    raise ValueError("Incomplete source")
        export_hd(source, target)
        if not target.is_file() or not 0 < target.stat().st_size <= MAX_BYTES:
            raise ValueError("Unsupported export size")
        source.unlink()
        def cleanup():
            try:
                temp.cleanup()
            finally:
                export_lock.release()
        result = FileResponse(target, media_type="video/mp4", filename="cineforge-720p.mp4",
                              background=BackgroundTask(cleanup),
                              headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
        handed_off = True
        return result
    except (httpx.HTTPError, OSError, ValueError, subprocess.SubprocessError):
        raise HTTPException(502, "HD export failed")
    finally:
        if not handed_off:
            try:
                if temp is not None:
                    temp.cleanup()
            finally:
                export_lock.release()
