"""Advisory configuration; no generation or downloads."""
def configuration():
    return {
        "documentation": "https://docs.comfy.org/tutorials/video/wan/wan2_2",
        "documented_repository": "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "canonical_repository": "Comfy-Org/Wan-2.2",
        "publisher_metadata_source": "https://huggingface.co/api/models/Comfy-Org/Wan-2.2?blobs=true",
        "publisher_metadata_revision": "5df3a4a3ed0628002308022198249dbbbd045d09",
        "documented_tasks": ["text-to-video", "image-to-video"],
        "documented_offload_vram_gb": 8,
        "experimental_smoke": {"width": 512, "height": 320, "frames": 17,
                               "fps": 24, "steps": 12, "cfg": 5,
                               "sampler": "uni_pc", "scheduler": "simple",
                               "clip_device": "cpu"},
        "official_sampler_settings_verified": False,
        "publisher_hashes_independently_verified": False,
        "t4_verified": False,
        "generation_enabled": False,
        "download_started": False,
        "paid_api_enabled": False,
    }
