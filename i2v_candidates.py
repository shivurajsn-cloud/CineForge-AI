"""Read-only research catalog; no model installation or generation."""

def image_video_candidates():
    return {
        "status": "research_only",
        "target_gpu": "Tesla T4",
        "generation_enabled": False,
        "paid_api_enabled": False,
        "download_started": False,
        "candidates": [
            {"model": "wan-2.2-ti2v-5b",
             "source": "https://github.com/Wan-Video/Wan2.2",
             "documented_example_vram_gb": 24,
             "status": "optimized_runtime_research_required",
             "t4_verified": False},
            {"model": "framepack",
             "source": "https://github.com/lllyasviel/FramePack",
             "documented_minimum_vram_gb": 6,
             "documented_gpu_families": ["RTX 30", "RTX 40", "RTX 50"],
             "status": "architecture_compatibility_check_required",
             "t4_verified": False},
            {"model": "wan-2.1-i2v",
             "status": "conservative_memory_gate",
             "t4_verified": False},
            {"model": "ltx-video",
             "status": "variant_research_required",
             "t4_verified": False},
        ],
    }
