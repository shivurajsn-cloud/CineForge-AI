
from pathlib import Path
import json

DRIVE_MODELS = Path(
    "/content/drive/MyDrive/CineForge-AI/models"
)

ENGINE_MODELS = Path(
    "/content/ComfyUI_Stable/models"
)

EXPECTED_MODELS = {
    "diffusion_models/wan2.2_ti2v_5B_fp16.safetensors":
        9999658848,
    "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors":
        6735906897,
    "vae/wan2.2_vae.safetensors":
        1409400960
}

def plan_model_links():

    results = []

    for relative, expected_size in EXPECTED_MODELS.items():

        source = DRIVE_MODELS / relative
        target = ENGINE_MODELS / relative

        status = "MANUAL_REVIEW_REQUIRED"

        source_safe = source.resolve().is_relative_to(
            DRIVE_MODELS.resolve()
        )

        target_safe = target.parent.resolve().is_relative_to(
            ENGINE_MODELS.resolve()
        )

        if not source_safe or not target_safe:

            status = "UNSAFE_PATH"

        elif not source.is_file():

            status = "SOURCE_MISSING"

        elif source.stat().st_size != expected_size:

            status = "SOURCE_SIZE_MISMATCH"

        elif target.is_symlink():

            if (
                target.is_file()
                and target.resolve() == source.resolve()
            ):
                status = "REUSE_EXISTING_LINK"

            else:
                status = "LINK_CONFLICT"

        elif target.exists():

            status = "EXISTING_FILE_CONFLICT"

        else:

            status = "LINK_CREATION_REQUIRED"

        results.append({
            "model": relative,
            "source": str(source),
            "target": str(target),
            "expected_size": expected_size,
            "status": status,
            "full_checksum_verified": False
        })

    statuses = [item["status"] for item in results]

    if all(s == "REUSE_EXISTING_LINK" for s in statuses):

        decision = "REUSE_EXISTING_MODEL_LINKS"

    elif all(
        s in [
            "REUSE_EXISTING_LINK",
            "LINK_CREATION_REQUIRED"
        ]
        for s in statuses
    ):

        decision = "LINK_APPROVAL_REQUIRED"

    else:

        decision = "MANUAL_MODEL_REVIEW_REQUIRED"

    return {
        "decision": decision,
        "models": results,
        "planning_only": True,
        "link_creation_allowed": False,
        "overwrite_allowed": False,
        "automatic_download_allowed": False,
        "real_generation_enabled": False
    }
