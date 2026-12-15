import os
from gpu_manager import gpu_plan

def detect_provider():
    if os.getenv("KAGGLE_KERNEL_RUN_TYPE") or os.getenv("KAGGLE_URL_BASE"):
        return "kaggle"
    if os.getenv("COLAB_RELEASE_TAG") or os.getenv("COLAB_GPU"):
        return "colab"
    return "local_or_other"

def provider_status():
    return {"backend_environment": detect_provider(),
            "engine": gpu_plan(),
            "automatic_switching": False,
            "remote_provisioning": False}
