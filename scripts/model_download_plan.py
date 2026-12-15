import json
import shutil
import argparse
from pathlib import Path

FILES = (
    ("diffusion_models", "wan2.1_t2v_1.3B_fp16.safetensors"),
    ("text_encoders", "umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    ("vae", "wan_2.1_vae.safetensors"),
)

def download_plan(root):
    root = Path(root)
    if not (root / "main.py").is_file():
        return {"status": "comfyui_not_found", "download_started": False}
    files = []
    for folder, name in FILES:
        path = root / "models" / folder / name
        present = path.is_file() and path.stat().st_size > 0
        files.append({"folder": folder, "filename": name, "present": present,
                      "integrity_verified": False})
    free = shutil.disk_usage(root).free
    missing = any(not item["present"] for item in files)
    return {"status": ("insufficient_disk" if free < 15 * 1024**3 else "download_needed") if missing else "files_present_unverified",
            "free_gib": round(free / 1024**3, 2), "files": files,
            "download_started": False, "paid_api_enabled": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("comfyui_root")
    args = parser.parse_args()
    print(json.dumps(download_plan(args.comfyui_root), indent=2))
