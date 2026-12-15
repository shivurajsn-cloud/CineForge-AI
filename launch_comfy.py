import argparse
import subprocess
import sys
from pathlib import Path

def build_command(root, mode):
    entry = Path(root).resolve() / "main.py"
    if not entry.is_file():
        raise FileNotFoundError(entry)
    flags = {"low_vram": ["--lowvram"], "balanced": ["--normalvram"], "high_vram": ["--highvram"]}
    if mode not in flags:
        raise ValueError("Unsupported memory mode")
    return [sys.executable, str(entry), "--listen", "127.0.0.1", "--port", "8188", *flags[mode]]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("comfyui_directory")
    parser.add_argument("--mode", choices=["low_vram", "balanced", "high_vram"], default="low_vram")
    args = parser.parse_args()
    command = build_command(args.comfyui_directory, args.mode)
    return subprocess.call(command, cwd=str(Path(args.comfyui_directory).resolve()))

if __name__ == "__main__":
    raise SystemExit(main())
