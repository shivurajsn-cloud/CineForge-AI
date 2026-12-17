"""Offline smoke-test preparation; never submits a job."""
from wan22_weights import wan22_weights_plan
from wan22_workflow import build_wan22_workflow

def smoke_plan():
    files = {e["folder"]: e["filename"] for e in wan22_weights_plan()["files"]}
    graph = build_wan22_workflow(files["diffusion_models"], files["text_encoders"],
                                 files["vae"], "A gentle camera movement across a mountain landscape")
    return {
        "status": "experimental_offline_plan",
        "workflow": graph,
        "target_gpu": "Tesla T4",
        "required_checks": [
            "verify_local_weight_hashes",
            "verify_installed_comfyui_node_input_schemas",
            "confirm_free_local_runtime",
            "confirm_idle_queue_and_available_memory",
            "explicit_operator_consent",
            "inspect_output_and_peak_memory",
        ],
        "publisher_metadata_source": "https://huggingface.co/api/models/Comfy-Org/Wan-2.2?blobs=true",
        "workflow_reference": "https://docs.comfy.org/tutorials/video/wan/wan2_2",
        "generation_enabled": False,
        "generation_started": False,
        "t4_verified": False,
        "paid_api_enabled": False,
    }
