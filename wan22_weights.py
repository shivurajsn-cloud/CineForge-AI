"""Remote metadata planning only; no local integrity or runtime verification."""

def wan22_weights_plan():
    return {
        "status": "metadata_only",
        "files": [
            {"filename": "wan2.2_ti2v_5B_fp16.safetensors",
             "folder": "diffusion_models", "approx_gb": 10.0,
             "repository": "Comfy-Org/Wan-2.2",
             "revision": "bcd839189de217703be0450c4f3736062a4a4873",
             "sha256": "456f901338bd9eadbded3828b819109a9b68e8a525ca5cf8d0049a69fcfeca1e"},
            {"filename": "wan2.2_vae.safetensors", "folder": "vae",
             "approx_gb": 1.4, "repository": "Comfy-Org/Wan-2.2",
             "revision": None, "sha256": None},
            {"filename": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
             "folder": "text_encoders", "approx_gb": 6.74,
             "repository": "Comfy-Org/Wan-2.1", "reuse_candidate": True,
             "revision": None, "sha256": None},
        ],
        "approx_total_gb": 18.14,
        "approx_additional_gb_if_encoder_verified": 11.4,
        "weights_verified": False,
        "download_started": False,
        "generation_enabled": False,
        "paid_api_enabled": False,
    }
