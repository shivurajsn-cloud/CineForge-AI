"""Read-only CPU validation of an exported CineForge recovery snapshot."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

MANIFEST_SHA = "cc9ae91ab95d5d5b1fac50d067daffa48b651a6150566320d5ed56aca0addea5"

def validate(root):
    root = Path(root)
    manifest = root / "manifest_v6.json"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Missing or unsafe manifest")
    data = manifest.read_bytes()
    if hashlib.sha256(data).hexdigest() != MANIFEST_SHA:
        raise ValueError("Manifest checksum mismatch")
    entries = json.loads(data)
    if len(entries) != 15:
        raise ValueError("Manifest count mismatch")
    seen = set()
    for entry in entries:
        name = entry["file"]
        if Path(name).name != name or name in seen or name in ("", ".", ".."):
            raise ValueError("Unsafe manifest entry")
        seen.add(name)
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Missing or unsafe file: " + name)
        raw = path.read_bytes()
        if len(raw) != entry["size_bytes"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError("Integrity mismatch: " + name)
    python_files = sorted(root.glob("*.py"))
    json_files = sorted(root.glob("*.json"))
    if len(python_files) != 20 or len(json_files) != 11:
        raise ValueError("Incomplete snapshot")
    for path in python_files + json_files:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Unsafe file")
        if path.suffix == ".py":
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        else:
            json.loads(path.read_bytes())
    config = json.loads((root / "service_config.json").read_bytes())
    if config.get("mock_only") is not True or any(config.get(key) is not False for key in (
        "automatic_startup_enabled", "automatic_restart_allowed",
        "automatic_download_allowed", "automatic_install_allowed", "real_generation_enabled"
    )):
        raise ValueError("Unsafe configuration")
    return {"manifest_entries_verified": len(seen), "python_syntax_checked": len(python_files),
            "json_parsed": len(json_files), "runtime_tested": False, "real_generation_enabled": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot")
    print(json.dumps(validate(parser.parse_args().snapshot), indent=2))
