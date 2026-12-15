import os
import httpx
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from video_outputs import video_outputs

def deliver_video(job_id, index, download=False):
    result = video_outputs(job_id)
    videos = result.get("videos", [])
    if index < 0 or index >= len(videos):
        raise HTTPException(404, "Video unavailable")
    item = videos[index]
    base = os.getenv("COMFYUI_URL", "").strip().rstrip("/")
    if not base:
        raise HTTPException(503, "Engine not configured")
    client = httpx.Client(timeout=30, follow_redirects=False)
    try:
        response = client.send(client.build_request("GET", base + "/view", params=item), stream=True)
        response.raise_for_status()
        length = int(response.headers.get("content-length", "0"))
        if length <= 0 or length > 256 * 1024 * 1024:
            raise ValueError("Unsupported output size")
    except (httpx.HTTPError, ValueError):
        client.close()
        raise HTTPException(502, "Video retrieval failed")
    def chunks():
        remaining = length
        try:
            for chunk in response.iter_bytes():
                if len(chunk) > remaining:
                    raise RuntimeError("Output exceeds declared length")
                remaining -= len(chunk)
                yield chunk
        finally:
            response.close()
            client.close()
    suffix = item["filename"].rsplit(".", 1)[-1].lower()
    media = {"mp4": "video/mp4", "webm": "video/webm", "mov": "video/quicktime"}[suffix]
    headers = {"Content-Length": str(length), "X-Content-Type-Options": "nosniff"}
    if download:
        headers["Content-Disposition"] = 'attachment; filename="cineforge-video.' + suffix + '"'
    return StreamingResponse(chunks(), media_type=media, headers=headers)
