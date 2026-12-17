"""Advisory local inference alternative; no execution or downloads."""

def ltx_local_plan():
    return {
        "status": "blocked_pending_precision_validation",
        "source": "https://github.com/Lightricks/LTX-Video/blob/main/configs/ltxv-2b-0.9.6-distilled.yaml",
        "source_blob_sha": "328d9291613f16ba191cb56f97340f3bfa4d341d",
        "checkpoint": "ltxv-2b-0.9.6-distilled-04-25.safetensors",
        "text_encoder": "PixArt-alpha/PixArt-XL-2-1024-MS",
        "upstream_precision": "bfloat16",
        "upstream_steps": 8,
        "upstream_guidance_scale": 1,
        "target_gpu": "Tesla T4",
        "reason": "T4 lacks native BF16 support; compatible precision must be validated",
        "prompt_enhancement_enabled": False,
        "generation_enabled": False,
        "weights_verified": False,
        "license_reviewed": False,
        "t4_verified": False,
        "download_started": False,
        "paid_api_enabled": False,
    }
