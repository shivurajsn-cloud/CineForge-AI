from workflow_manager import runtime_info

GIB = 1024 ** 3

def gpu_plan():
    result = runtime_info()
    if result.get("status") != "connected":
        return {"status": result.get("status", "unknown"), "mode": "unavailable"}
    devices = [d for d in result.get("devices", []) if str(d.get("type", "")).lower() in {"cuda", "xpu", "mps"} and isinstance(d.get("vram_free"), (int, float))]
    if not devices:
        return {"status": "connected", "mode": "no_supported_gpu_detected"}
    device = max(devices, key=lambda d: d["vram_free"])
    free = max(0, device["vram_free"]) / GIB
    mode = "low_vram" if free < 12 else "balanced" if free < 24 else "high_vram"
    return {"status": "connected", "mode": mode, "device": device.get("name"), "free_gib": round(free, 2), "recommendations": {"sequential_loading": True, "cpu_offload": mode == "low_vram", "prefer_quantized_weights": mode != "high_vram", "start_with_short_clips": True}, "applied": False}
