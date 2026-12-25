"""Connect a newly launched guarded engine for read-only backend queries."""
from recovered_guarded_engine_launcher import launch_guarded_engine
from recovered_engine_startup_verifier import verify_started_engine
from urllib.request import build_opener, ProxyHandler
from recovered_engine_discovery import NoRedirect
import json

class ReadOnlyEngineSession:
    def __init__(self, layout, launch):
        self._layout = dict(layout)
        self._launch = dict(launch)

    def query(self, endpoint):
        if endpoint not in ("/system_stats", "/object_info", "/queue"):
            raise PermissionError("ENGINE_ACCESS_LOCKED")
        evidence = verify_started_engine(self._layout, self._launch, approved=True)
        if evidence.get("startup_verified") is not True:
            raise RuntimeError("ENGINE_REVIEW_REQUIRED")
        opener = build_opener(ProxyHandler({}), NoRedirect())
        with opener.open("http://127.0.0.1:8188" + endpoint, timeout=10) as response:
            data = response.read(32*1024**2+1)
            if response.status != 200 or len(data)>32*1024**2:
                raise RuntimeError("INVALID_ENGINE_RESPONSE")
        payload = json.loads(data)
        if not isinstance(payload, dict):
            raise RuntimeError("INVALID_ENGINE_RESPONSE")
        return payload

def open_engine_session(layout, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", read_only=True,
                  connection_applied=False, real_generation_enabled=False)
    if approved is not True:
        return result, None
    launch = launch_guarded_engine(layout, approved=True)
    if launch.get("process_spawned") is not True:
        return dict(result, status=launch.get("status", "ENGINE_REVIEW_REQUIRED")), None
    evidence = verify_started_engine(layout, launch, approved=True)
    if evidence.get("startup_verified") is not True:
        return dict(result, status="ENGINE_STARTUP_REVIEW_REQUIRED", launch=launch), None
    return dict(result, status="READ_ONLY_SESSION_READY", connection_applied=True,
                launch=launch), ReadOnlyEngineSession(layout, launch)
