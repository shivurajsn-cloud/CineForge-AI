"""One-shot engine middleware; not installed in the existing read-only engine."""
import json
import uuid
import hashlib
import hmac
import re
import time
from threading import Lock

READ_ONLY = frozenset(("/system_stats", "/object_info", "/queue"))
MAX_PAYLOAD = 65536

def build_generation_gate(web, *, secret, payload_sha256, approved=False, startup_window_seconds=60, require_arm=False):
    if approved is not True:
        raise PermissionError("APPROVAL_REQUIRED")
    if not isinstance(secret, str) or not re.fullmatch(r"[0-9a-f]{64}", secret):
        raise ValueError("INVALID_SECRET")
    if not isinstance(payload_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", payload_sha256):
        raise ValueError("INVALID_DIGEST")
    if type(startup_window_seconds) is not int or not 1 <= startup_window_seconds <= 900:
        raise ValueError("INVALID_AUTHORIZATION_WINDOW")
    if type(require_arm) is not bool:
        raise ValueError("INVALID_ARM_POLICY")
    lock = Lock()
    armed_until = None
    used = False
    accepted_id = None
    history_until = 0
    expires = time.monotonic() + startup_window_seconds

    @web.middleware
    async def gate(request, handler):
        nonlocal used, armed_until, accepted_id, history_until
        def denied():
            return web.json_response({"error":"ENGINE_ACCESS_LOCKED"}, status=403)
        if request.method == "GET" and request.path in READ_ONLY:
            return await handler(request)
        if request.method == "GET" and request.path.startswith("/history/"):
            token = request.headers.get("Authorization", "")
            with lock:
                allowed = (require_arm and accepted_id is not None
                           and request.path == "/history/" + accepted_id
                           and not getattr(request, "query_string", "")
                           and time.monotonic() < history_until
                           and token.isascii() and hmac.compare_digest(token, "Bearer " + secret))
            return await handler(request) if allowed else denied()
        if request.method != "POST" or request.path not in ("/prompt", "/cineforge/arm"):
            return denied()
        token = request.headers.get("Authorization", "")
        if not token.isascii() or not hmac.compare_digest(token, "Bearer " + secret):
            return denied()
        if request.content_type != "application/json" or request.headers.get("Content-Encoding", "identity") != "identity":
            return denied()
        if request.content_length is None or not 0 < request.content_length <= MAX_PAYLOAD:
            return denied()
        body = await request.read()
        if len(body) != request.content_length or len(body)>MAX_PAYLOAD:
            return denied()
        if not hmac.compare_digest(hashlib.sha256(body).hexdigest(), payload_sha256):
            return denied()
        with lock:
            if used or time.monotonic() >= expires:
                return denied()
            if request.path == "/cineforge/arm":
                if not require_arm or armed_until is not None:
                    return denied()
                armed_until = min(expires, time.monotonic() + 60)
                return web.json_response({"armed": True}, status=200)
            if require_arm and (armed_until is None or time.monotonic() >= armed_until):
                return denied()
            used = True
        response = await handler(request)
        if require_arm:
            try:
                if response.status == 200 and len(response.body) <= MAX_PAYLOAD:
                    data = json.loads(response.body)
                    candidate = data["prompt_id"]
                    if type(candidate) is str and str(uuid.UUID(candidate)) == candidate and data.get("node_errors") == {}:
                        with lock:
                            accepted_id = candidate
                            history_until = time.monotonic() + 3600
            except (AttributeError, TypeError, ValueError, KeyError):
                pass
        return response
    return gate
