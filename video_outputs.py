import re
from pathlib import PurePosixPath
from workflow_manager import fetch_engine

def video_outputs(job_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", job_id):
        return {"status": "invalid_job_id"}
    result = fetch_engine("/history/" + job_id)
    if result["status"] != "connected":
        return result
    job = result["data"].get(job_id)
    if not isinstance(job, dict):
        return {"status": "not_in_history"}
    videos = []
    for node in job.get("outputs", {}).values():
        if not isinstance(node, dict):
            continue
        for key in ("videos", "gifs", "images"):
            for item in node.get(key, []):
                if not isinstance(item, dict) or item.get("type") != "output":
                    continue
                name = item.get("filename")
                folder = item.get("subfolder", "")
                if not isinstance(name, str) or not isinstance(folder, str):
                    continue
                if "/" in name or "\\" in name or "\\" in folder or folder.startswith("/") or ".." in PurePosixPath(folder).parts:
                    continue
                if PurePosixPath(name).suffix.lower() not in {".mp4", ".webm", ".mov"}:
                    continue
                videos.append({"filename": name, "subfolder": folder, "type": "output"})
    return {"status": "connected", "videos": videos}
