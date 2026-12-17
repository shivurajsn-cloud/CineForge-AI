"""Explicit opt-in downloader; caller must supply independently trusted metadata."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request
from wan22_download_preflight import preflight
from wan22_weights import wan22_weights_plan
from wan22_live_metadata import verify

def _install(root, entries, *, download=False):
    if download is not True:
        raise ValueError("Explicit download consent required")
    root = Path(root).resolve()
    entries = list(entries)
    plan = preflight(root, entries)
    if not plan["root_disk_sufficient"]:
        raise OSError("Insufficient disk space")
    for entry, state in zip(entries, plan["files"]):
        if state["verified"]:
            continue
        folder, name = entry["folder"], entry["filename"]
        repo = "Wan-2.2"
        target = root / "models" / folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.resolve().is_relative_to(root):
            raise ValueError("Unsafe target")
        size = entry["size"]
        if shutil.disk_usage(target.parent).free < size + 1024**3:
            raise OSError("Insufficient destination disk space")
        url = f"https://huggingface.co/Comfy-Org/{repo}/resolve/{entry['revision']}/split_files/{folder}/{name}"
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".wan22-", suffix=".part", delete=False) as out:
                temporary = Path(out.name)
                h = hashlib.sha256()
                remaining = size
                with urllib.request.urlopen(url, timeout=120) as response:
                    while remaining:
                        chunk = response.read(min(1024**2, remaining))
                        if not chunk:
                            raise IOError("Incomplete download")
                        out.write(chunk)
                        h.update(chunk)
                        remaining -= len(chunk)
                    if response.read(1):
                        raise IOError("Unexpected file size")
                if h.hexdigest() != entry["sha256"]:
                    raise IOError("SHA256 mismatch")
                out.flush()
                os.fsync(out.fileno())
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return preflight(root, entries)


def install(root, entries, *, download=False):
    if download is not True:
        raise ValueError("Explicit download consent required")
    root = Path(root).resolve()
    if not (root / "main.py").is_file():
        raise ValueError("ComfyUI not found")
    lock = root / ".cineforge-wan22-download.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise RuntimeError("Download locked; verify no installer is running before manual lock removal") from exc
    try:
        os.close(fd)
        entries = list(entries)
        if entries != wan22_weights_plan()["files"]:
            raise ValueError("Configured manifest required")
        evidence = verify()
        if evidence.get("status") != "supplied_metadata_matches" or evidence.get("source_authenticated") is not True:
            raise OSError("Publisher metadata verification failed")
        return _install(root, entries, download=True)
    finally:
        lock.unlink()
