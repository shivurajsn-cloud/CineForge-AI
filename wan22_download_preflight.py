"""Read-only preflight. No network, downloads, or file mutation."""
import hashlib
import re
import shutil
from pathlib import Path

ALLOWED = {
    ("diffusion_models", "wan2.2_ti2v_5B_fp16.safetensors"),
    ("vae", "wan2.2_vae.safetensors"),
    ("text_encoders", "umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
}

def preflight(root, entries):
    root = Path(root).resolve()
    if not (root / "main.py").is_file():
        raise ValueError("ComfyUI not found")
    seen = set()
    pending = 0
    results = []
    for entry in entries:
        key = (entry["folder"], entry["filename"])
        if key not in ALLOWED or key in seen:
            raise ValueError("Invalid or duplicate file")
        seen.add(key)
        size = entry.get("size")
        sha = entry.get("sha256")
        rev = entry.get("revision")
        if (type(size) is not int or size <= 0 or
                not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{64}", sha) or
                not isinstance(rev, str) or not re.fullmatch("[0-9a-f]{40}", rev)):
            raise ValueError("Complete trusted metadata required")
        target = root / "models" / key[0] / key[1]
        if not target.resolve().is_relative_to(root):
            raise ValueError("Unsafe target")
        verified = False
        if target.is_file() and target.stat().st_size == size:
            with target.open("rb") as stream:
                verified = hashlib.file_digest(stream, "sha256").hexdigest() == sha
        if not verified:
            pending += size
        results.append({"filename": key[1], "verified": verified})
    if seen != ALLOWED:
        raise ValueError("Incomplete model inventory")
    free = shutil.disk_usage(root).free
    return {"files": results, "pending_bytes": pending, "free_bytes": free,
            "root_disk_sufficient": free >= pending + (1024**3 if pending else 0),
            "download_started": False, "generation_enabled": False,
            "paid_api_enabled": False}
