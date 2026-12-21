"""Read-only local ComfyUI discovery; never starts or configures services."""
import os
import json
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request
from urllib.error import URLError

LOCAL_ENGINE = "http://127.0.0.1:8188"
MAX_RESPONSE_BYTES = 1024 * 1024


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _probe():
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    request = Request(LOCAL_ENGINE + "/system_stats", method="GET")
    with opener.open(request, timeout=3) as response:
        if response.status != 200:
            return False
        body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            return False
        data = json.loads(body)
        return (
            isinstance(data, dict)
            and isinstance(data.get("system"), dict)
            and isinstance(data.get("devices"), list)
        )


def connection_plan():
    """Report a candidate only; do not change COMFYUI_URL or authorize jobs."""
    result = {
        "status": "UNREACHABLE",
        "candidate_url": None,
        "engine_detected": False,
        "identity_verified": False,
        "read_only": True,
        "connection_applied": False,
        "mock_only": True,
        "real_generation_enabled": False,
        "automatic_startup_enabled": False,
        "automatic_restart_allowed": False,
        "automatic_install_allowed": False,
        "automatic_download_allowed": False,
    }
    configured = os.getenv("COMFYUI_URL", "").strip().rstrip("/")
    if configured and configured != LOCAL_ENGINE:
        result["status"] = "MANUAL_CONFIGURATION_REVIEW_REQUIRED"
        return result
    try:
        if not _probe():
            result["status"] = "INVALID_RESPONSE"
            return result
    except (ValueError, UnicodeError):
        result["status"] = "INVALID_RESPONSE"
        return result
    except (OSError, URLError):
        return result
    result.update(
        status="LOCAL_ENGINE_CANDIDATE",
        candidate_url=LOCAL_ENGINE,
        engine_detected=True,
    )
    return result
