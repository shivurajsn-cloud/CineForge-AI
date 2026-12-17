"""Publisher metadata matched against Hugging Face API on 2026-12-17.
Local file contents and runtime compatibility remain unverified.
"""
REVISION = "5df3a4a3ed0628002308022198249dbbbd045d09"

def wan22_weights_plan():
    files = [
        dict(folder="diffusion_models", filename="wan2.2_ti2v_5B_fp16.safetensors",
             size=9999658848, sha256="456f901338bd9eadbded3828b819109a9b68e8a525ca5cf8d0049a69fcfeca1e"),
        dict(folder="vae", filename="wan2.2_vae.safetensors",
             size=1409400960, sha256="e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156"),
        dict(folder="text_encoders", filename="umt5_xxl_fp8_e4m3fn_scaled.safetensors",
             size=6735906897, sha256="c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68",
             reuse_candidate=True),
    ]
    for entry in files:
        entry.update(repository="Comfy-Org/Wan-2.2", revision=REVISION)
    return dict(status="publisher_metadata_pinned", files=files,
                source="https://huggingface.co/api/models/Comfy-Org/Wan-2.2?blobs=true",
                repository_license="apache-2.0",
                publisher_metadata_checked_on="2026-12-17",
                publisher_metadata_matches=True,
                total_bytes=sum(e["size"] for e in files),
                additional_bytes_if_encoder_verified=sum(e["size"] for e in files[:2]),
                weights_verified=False, download_started=False,
                generation_enabled=False, paid_api_enabled=False)
