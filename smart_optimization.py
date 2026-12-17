"""Advisory mode selection; memory thresholds are not safety guarantees."""
from gpu_manager import gpu_plan
from generation_modes import PRESETS

REFERENCE_SECONDS = {"fast": 257.35, "balanced": 637, "quality": 1872}

def recommend_mode(preference="speed"):
    if preference not in ("speed", "balanced", "quality"):
        raise ValueError("Unknown preference")
    gpu = gpu_plan()
    tier = gpu.get("mode")
    if gpu.get("status") != "connected" or tier not in ("low_vram", "balanced", "high_vram") or gpu.get("free_gib", 0) <= 0:
        return {"status": "waiting", "mode": None, "generation_started": False}
    mode = "fast"
    if preference != "speed" and tier in ("balanced", "high_vram"):
        mode = "balanced"
    if preference == "quality" and tier == "high_vram":
        mode = "quality"
    width, height, steps = PRESETS[mode]
    return {"status": "recommended", "mode": mode, "preference": preference,
            "width": width, "height": height, "steps": steps,
            "reference_t4_seconds": REFERENCE_SECONDS[mode],
            "time_is_prediction": False, "memory_safety_verified": False,
            "generation_started": False, "gpu": gpu}
