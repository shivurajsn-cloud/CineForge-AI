from gpu_manager import gpu_plan
from generation_queue import load_workflow

# Prototype preference, not a verified model memory requirement.
ORDER = {
    "low_vram": ("wan-2.1", "ltx-video", "framepack", "wan-2.2"),
    "balanced": ("wan-2.1", "ltx-video", "framepack", "wan-2.2"),
    "high_vram": ("wan-2.2", "wan-2.1", "ltx-video", "framepack"),
}

def recommend_model():
    plan = gpu_plan()
    mode = plan.get("mode")
    if plan.get("status") != "connected" or mode not in ORDER:
        return {"status": "gpu_unavailable"}
    for model in ORDER[mode]:
        if load_workflow(model) is not None:
            return {"status": "candidate", "model": model, "mode": mode,
                    "weights_verified": False, "generation_ready": False}
    return {"status": "workflow_not_available", "mode": mode}
