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
    if not isinstance(status, dict):
        return {"status": "invalid_response"}
    result = {"status": status.get("status_str", "unknown"), "completed": status.get("completed", False)}
    messages = status.get("messages", [])
    if result["status"] == "error" and isinstance(messages, list):
        for message in messages:
            if not isinstance(message, (list, tuple)) or len(message) != 2 or message[0] != "execution_error" or not isinstance(message[1], dict):
                continue
            error = message[1]
            kind = str(error.get("exception_type", "")).lower()
            detail = str(error.get("exception_message", "")).lower()
            if "defaultcpuallocator" in detail or "cpu out of memory" in detail or kind == "memoryerror" or kind == "builtins.memoryerror":
                result.update({"error_code": "host_out_of_memory", "recovery": {
                    "automatic_retry": False,
                    "actions": ["wait_until_queue_idle", "inspect_host_memory", "use_smaller_workflow"]
                }})
                break
            if "outofmemoryerror" in kind or "cuda out of memory" in detail or "cuda_error_out_of_memory" in detail or "cublas_status_alloc_failed" in detail:
                result.update({"error_code": "gpu_out_of_memory", "recovery": {
                    "automatic_retry": False,
                    "actions": ["wait_until_queue_idle", "request_memory_release", "use_low_vram_mode", "use_smaller_workflow"]
                }})
                break
    return result
