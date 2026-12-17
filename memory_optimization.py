"""Read-only memory advice; never restart engines or retry generation."""
from gpu_manager import gpu_plan

def memory_optimization_plan():
    gpu = gpu_plan()
    tier = gpu.get("mode")
    result = {"gpu": gpu, "applied": False, "automatic_retry": False,
              "memory_safety_verified": False, "memory_release_requested": False}
    if gpu.get("status") != "connected" or tier not in ("low_vram", "balanced", "high_vram") or gpu.get("free_gib", 0) <= 0:
        return {**result, "status": "waiting", "launch_mode": None,
                "recommended_generation_mode": None}
    low = tier == "low_vram"
    return {**result, "status": "advisory", "launch_mode": tier,
            "launch_args": ["--mode", tier, "--precision", "default"],
            "recommended_generation_mode": "fast" if low else "balanced",
            "sequential_loading_recommended": True,
            "cpu_offload_recommended": low,
            "release_only_when_idle": True,
            "oom_recovery": ["wait_until_queue_idle", "request_memory_release",
                             "check_gpu_memory_again", "select_fast_mode",
                             "retry_manually_if_ready"],
            "restart_required_for_launch_mode_change": True}
