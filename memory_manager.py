import os
import httpx

def release_memory():
    base = os.environ.get("COMFYUI_URL", "").strip().rstrip("/")
    if not base:
        return {"status": "not_configured"}
    try:
        with httpx.Client(timeout=10, follow_redirects=False) as client:
            response = client.get(base + "/queue")
            response.raise_for_status()
            queue = response.json()
            if not isinstance(queue, dict) or not all(isinstance(queue.get(k), list) for k in ("queue_running", "queue_pending")):
                return {"status": "invalid_queue"}
            if queue["queue_running"] or queue["queue_pending"]:
                return {"status": "busy"}
            response = client.post(base + "/free", json={"unload_models": True, "free_memory": True})
            response.raise_for_status()
            return {"status": "requested", "memory_release_verified": False}
    except (httpx.HTTPError, ValueError):
        return {"status": "unconfirmed"}
