"""Advisory readiness for Wan 2.1 I2V 14B; no submission or download."""
from gpu_manager import gpu_plan
from workflow_manager import available_nodes

REQUIRED_NODES = frozenset({
    "LoadImage", "UNETLoader", "CLIPLoader", "VAELoader",
    "CLIPVisionLoader", "CLIPVisionEncode", "CLIPTextEncode",
    "WanImageToVideo", "KSampler", "VAEDecode", "CreateVideo", "SaveVideo",
})

def wan_i2v_readiness():
    gpu = gpu_plan()
    result = {"model": "wan-2.1-i2v", "variant": "14B",
              "gpu": gpu, "generation_enabled": False,
              "weights_verified": False, "workflow_verified": False,
              "memory_safety_verified": False, "download_started": False,
              "paid_api_enabled": False}
    if gpu.get("status") != "connected":
        return {**result, "status": "waiting", "reason": "engine_unavailable"}
    # Conservative development gate, not a measured model requirement.
    if gpu.get("mode") != "high_vram" or gpu.get("free_gib", 0) < 24:
        return {**result, "status": "blocked", "reason": "experimental_memory_gate"}
    nodes = available_nodes()
    if nodes.get("status") != "connected":
        return {**result, "status": "waiting", "reason": "node_inventory_unavailable"}
    missing = sorted(REQUIRED_NODES - set(nodes.get("nodes", [])))
    return {**result, "status": "missing_nodes" if missing else "nodes_available",
            "missing_nodes": missing}
