import os
import re
import httpx

def fetch_engine(path):
    base = os.getenv("COMFYUI_URL", "").strip().rstrip("/")
    if not base:
        return {"status": "not_configured"}
    try:
        response = httpx.get(base + path, timeout=10, follow_redirects=False)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            return {"status": "invalid_response"}
        return {"status": "connected", "data": data}
    except (httpx.HTTPError, ValueError):
        return {"status": "unreachable"}

def runtime_info():
    result = fetch_engine("/system_stats")
    if result["status"] != "connected":
        return result
    devices = result["data"].get("devices", [])
    return {"status": "connected", "devices": [
        {k: d.get(k) for k in ("name", "type", "vram_total", "vram_free")}
        for d in devices if isinstance(d, dict)
    ] if isinstance(devices, list) else []}

def available_nodes():
    result = fetch_engine("/object_info")
    if result["status"] != "connected":
        return result
    return {"status": "connected", "nodes": sorted(result["data"])}

def job_status(job_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", job_id):
        return {"status": "invalid_job_id"}
    result = fetch_engine("/history/" + job_id)
    if result["status"] != "connected":
        return result
    job = result["data"].get(job_id)
    if not isinstance(job, dict):
        return {"status": "not_in_history"}
    status = job.get("status", {})
    return {"status": status.get("status_str", "unknown"), "completed": status.get("completed", False)}
