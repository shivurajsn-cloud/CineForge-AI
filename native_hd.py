"""Experimental native-resolution workflow builder; no GPU submission."""
from generation_modes import apply_mode

def native_hd_plan(gpu):
    # Conservative screening heuristic, not a measured VRAM requirement.
    eligible = (gpu.get("status") == "connected"
                and gpu.get("mode") == "high_vram"
                and gpu.get("free_gib", 0) >= 24)
    return {"status": "eligible_for_experiment" if eligible else "blocked",
            "width": 1280, "height": 720, "frames": 17, "fps": 16,
            "steps": 12, "experimental": True,
            "memory_safety_verified": False, "generation_started": False}

def build_native_hd_workflow(workflow, gpu):
    if native_hd_plan(gpu)["status"] != "eligible_for_experiment":
        raise ValueError("Experimental HD requires at least 24 GiB reported free VRAM")
    result = apply_mode(workflow, "fast")
    latent = next(node for node in result.values()
                  if node.get("class_type") == "EmptyHunyuanLatentVideo")
    latent["inputs"].update(width=1280, height=720, length=17)
    return result
