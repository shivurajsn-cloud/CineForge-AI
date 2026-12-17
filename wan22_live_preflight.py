"""Run on the same machine as ComfyUI; never submits or downloads."""
import argparse
import json
from free_fallback import fallback_plan
from workflow_manager import fetch_engine
from wan22_download_preflight import preflight
from wan22_weights import wan22_weights_plan
from wan22_schema_check import inspect_schema
from wan22_gpu_preflight import evaluate_preflight

def live_preflight(root):
    runtime = fallback_plan()
    if runtime.get("status") != "local_candidate":
        return evaluate_preflight(runtime, None, None, None)
    try:
        weights = preflight(root, wan22_weights_plan()["files"])
    except (OSError, ValueError):
        weights = None
    response = fetch_engine("/object_info")
    schema = inspect_schema(response.get("data") if response.get("status") == "connected" else None)
    queue = fetch_engine("/queue")
    return evaluate_preflight(runtime, weights, schema, queue)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comfy_root", help="Local ComfyUI installation directory")
    args = parser.parse_args()
    print(json.dumps(live_preflight(args.comfy_root), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
