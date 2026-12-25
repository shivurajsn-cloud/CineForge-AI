"""One-shot engine middleware; not installed in the existing read-only engine."""
import hashlib
import hmac
import re
import time
from threading import Lock

READ_ONLY = frozenset(("/system_stats", "/object_info", "/queue"))
MAX_PAYLOAD = 65536

def build_generation_gate(web, *, secret, payload_sha256, approved=False, startup_window_seconds=60):
    if approved is not True:
        raise PermissionError("APPROVAL_REQUIRED")
    if not isinstance(secret, str) or not re.fullmatch(r"[0-9a-f]{64}", secret):
        raise ValueError("INVALID_SECRET")
    if not isinstance(payload_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", payload_sha256):
        raise ValueError("INVALID_DIGEST")
    if type(startup_window_seconds) is not int or not 1 <= startup_window_seconds <= 900:
        raise ValueError("INVALID_AUTHORIZATION_WINDOW")
    lock = Lock()
    used = False
    expires = time.monotonic() + startup_window_seconds

    @web.middleware
    async def gate(request, handler):
        nonlocal used
        def denied():
            return web.json_response({"error":"ENGINE_ACCESS_LOCKED"}, status=403)
        if request.method == "GET" and request.path in READ_ONLY:
            return await handler(request)
        if request.method != "POST" or request.path != "/prompt":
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
            used = True
        return await handler(request)
    return gate
