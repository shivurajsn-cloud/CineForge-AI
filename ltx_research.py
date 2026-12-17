"""Research metadata only; does not install, download or execute LTX."""

def ltx_research_plan():
    return {
        "model": "ltx-video",
        "candidate": "ltxv-2b-0.9.6-distilled",
        "alternative": "ltxv-2b-0.9.8-distilled",
        "source": "https://github.com/Lightricks/LTX-Video",
        "comfyui_source": "https://github.com/Lightricks/ComfyUI-LTXVideo",
        "documented_workflow": "ltxvideo-i2v-distilled.json",
        "supported_tasks_documented": ["text-to-video", "image-to-video"],
        "target_gpu": "Tesla T4",
        "use_optional_fp8_kernels": False,
        "minimum_vram_gib": None,
        "status": "research_only",
        "license_reviewed": False,
        "workflow_verified": False,
        "weights_verified": False,
        "t4_verified": False,
        "generation_enabled": False,
        "download_started": False,
        "paid_api_enabled": False,
    }
