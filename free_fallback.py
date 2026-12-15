import os
from credit_collector import credit_status
from credit_selection import selection_plan
from gpu_manager import gpu_plan
from auto_generation import auto_generate
from free_only import generation_allowed
from urllib.parse import urlsplit

def fallback_plan():
    credits = selection_plan(credit_status()["providers"])
    result = {"paid_usage_enabled": False, "external_generation_authorized": False,
              "credit_candidate": credits["candidate"]}
    # Only a loopback engine is eligible; operator must confirm no paid runtime.
    try:
        url = urlsplit(os.getenv("COMFYUI_URL", ""))
        local = (url.scheme == "http" and url.hostname in ("127.0.0.1", "::1", "localhost")
                 and not url.username and not url.password and not url.query and not url.fragment
                 and url.path in ("", "/"))
    except ValueError:
        local = False
    if not local or os.getenv("CINEFORGE_FREE_RUNTIME_CONFIRMED") != "1":
        return {**result, "status": "waiting", "reason": "free_local_runtime_not_confirmed"}
    gpu = gpu_plan()
    if gpu.get("status") != "connected" or gpu.get("mode") not in ("low_vram", "balanced", "high_vram") or gpu.get("free_gib", 0) <= 0:
        return {**result, "status": "waiting", "reason": "gpu_unavailable"}
    return {**result, "status": "local_candidate", "gpu": gpu, "cost_independently_verified": False}

def fallback_generate(prompt):
    plan = fallback_plan()
    if plan["status"] != "local_candidate":
        return plan
    return {**auto_generate(prompt), "route": "local_gpu", "paid_usage_enabled": False}
