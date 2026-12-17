"""Read-only Wan 2.2 TI2V-5B experimental planning."""

def wan22_low_vram_plan():
    return {
        "model": "wan-2.2-ti2v-5b",
        "status": "research_only",
        "target_gpu": "Tesla T4",
        "documented_example_vram_gb": 24,
        "supported_cli_sizes": ["704*1280", "1280*704"],
        "experimental_frame_num": 17,
        "experimental_sample_steps": 12,
        "offload_model": True,
        "t5_cpu": True,
        "convert_model_dtype": True,
        "smaller_resolution_supported_by_stock_cli": False,
        "source": "https://github.com/Wan-Video/Wan2.2/blob/main/generate.py",
        "size_source": "https://github.com/Wan-Video/Wan2.2/blob/main/wan/configs/__init__.py",
        "generation_enabled": False,
        "memory_safety_verified": False,
        "t4_verified": False,
        "weights_verified": False,
        "download_started": False,
        "paid_api_enabled": False,
    }
