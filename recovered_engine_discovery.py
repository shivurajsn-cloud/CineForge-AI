"""Read-only discovery of an existing local engine and required nodes."""
import json
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler
from backend_connection_manager import connection_plan

REQUIRED_NODES = ("UNETLoader", "CLIPLoader", "VAELoader", "CLIPTextEncode",
                  "KSampler", "VAEDecode", "Wan22ImageToVideoLatent",
                  "CreateVideo", "SaveVideo", "LoadImage")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def discover_engine(*, approved=False):
    result = dict(status="APPROVAL_REQUIRED", nodes_ready=False,
                  identity_verified=False, connection_applied=False,
                  services_started=False, real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        candidate = connection_plan()
        if candidate.get("status") != "LOCAL_ENGINE_CANDIDATE":
            return dict(result, status="ENGINE_DISCOVERY_REVIEW_REQUIRED")
        opener = build_opener(ProxyHandler({}), NoRedirect())
        with opener.open("http://127.0.0.1:8188/object_info", timeout=10) as response:
            raw = response.read(32*1024**2+1)
            if response.status != 200 or len(raw)>32*1024**2:
                raise ValueError("INVALID_NODE_RESPONSE")
        nodes = json.loads(raw)
        if not isinstance(nodes, dict):
            raise ValueError("INVALID_NODES")
        missing = [name for name in REQUIRED_NODES if not isinstance(nodes.get(name), dict)]
        return dict(result, status="ENGINE_IDENTITY_REVIEW_REQUIRED" if not missing else "ENGINE_NODES_REVIEW_REQUIRED",
                    nodes_ready=not missing, missing_nodes=missing)
    except Exception:
        return dict(result, status="ENGINE_DISCOVERY_REVIEW_REQUIRED")
