import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import urllib.request
from model_download_plan import FILES

BASE = "https://huggingface.co/Comfy-Org/Wan-2.1"

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def install(root):
    root = Path(root).resolve()
    if not (root / "main.py").is_file():
        raise ValueError("ComfyUI not found")
    with urllib.request.urlopen(BASE.replace("/Comfy-Org/", "/api/models/Comfy-Org/") + "?blobs=true", timeout=60) as response:
        metadata = json.load(response)
    revision = metadata["sha"]
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("Invalid revision")
    entries = {x["rfilename"]: x for x in metadata["siblings"]}
    for folder, name in FILES:
        relative = f"split_files/{folder}/{name}"
        info = entries[relative]["lfs"]
        expected = info["sha256"]
        size = info["size"]
        target = root / "models" / folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file() and target.stat().st_size == size and digest(target) == expected:
            print("Verified:", name, flush=True)
            continue
        if shutil.disk_usage(target.parent).free < size + 1024**3:
            raise OSError("Insufficient disk space")
        print("Downloading:", name, flush=True)
        temporary = target.with_suffix(".safetensors.part")
        try:
            with urllib.request.urlopen(f"{BASE}/resolve/{revision}/{relative}", timeout=120) as response, temporary.open("xb") as out:
                remaining = size
                while remaining:
                    chunk = response.read(min(1024 * 1024, remaining))
                    if not chunk:
                        raise IOError("Incomplete download")
                    out.write(chunk)
                    remaining -= len(chunk)
                if response.read(1):
                    raise IOError("Unexpected file size")
            if digest(temporary) != expected:
                raise IOError("SHA256 mismatch")
            os.replace(temporary, target)
            print("Verified:", name, flush=True)
        finally:
            temporary.unlink(missing_ok=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("comfyui_root")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    if not args.download:
        parser.error("Explicit --download required")
    install(args.comfyui_root)
