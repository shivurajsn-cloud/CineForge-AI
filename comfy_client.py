import os
import httpx

def connection_status():
    url = os.getenv("COMFYUI_URL", "").strip().rstrip("/")
    if not url:
        return {"status": "not_configured"}
    try:
        response = httpx.get(url + "/system_stats", timeout=5, follow_redirects=False)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or "system" not in data:
            return {"status": "invalid_response"}
        return {"status": "connected"}
    except (httpx.HTTPError, ValueError):
        return {"status": "unreachable"}
