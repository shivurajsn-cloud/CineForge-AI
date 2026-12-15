import json
import sys
from pathlib import Path
import urllib.request

def check():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def get(path):
        with opener.open("http://127.0.0.1:8188" + path, timeout=15) as response:
            return json.load(response)
    try:
        stats = get("/system_stats")
        nodes = get("/object_info")
        workflow = json.loads((Path(__file__).resolve().parents[1] / "workflows/wan-2.1.json").read_text())
        missing = sorted({node["class_type"] for node in workflow.values()} - set(nodes))
        devices = [d for d in stats.get("devices", []) if d.get("type") == "cuda"]
        return {"engine_connected": True, "cuda_detected": bool(devices),
                "devices": devices, "missing_nodes": missing,
                "generation_tested": False, "cost_verified": False}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {"engine_connected": False, "error": type(exc).__name__,
                "generation_tested": False, "cost_verified": False}

if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result.get("cuda_detected") and not result.get("missing_nodes") else 1)
