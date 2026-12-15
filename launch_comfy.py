import argparse
import subprocess
import sys
from pathlib import Path

def build_command(root, mode, precision='default'):
    entry = Path(root).resolve() / "main.py"
    if not entry.is_file():
        raise FileNotFoundError(entry)
    flags = {"low_vram": ["--lowvram"], "balanced": ["--normalvram"], "high_vram": ["--highvram"]}
    if mode not in flags:
        raise ValueError("Unsupported memory mode")
    precision_flags = {"default": [], "fp8_e4m3fn": ["--fp8_e4m3fn-unet"]}
    if precision not in precision_flags:
        raise ValueError("Unsupported weight precision")
    return [sys.executable, str(entry), "--listen", "127.0.0.1", "--port", "8188", *flags[mode], *precision_flags[precision]]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("comfyui_directory")
    parser.add_argument("--mode", choices=["low_vram", "balanced", "high_vram"], default="low_vram")
    parser.add_argument('--precision', choices=['default', 'fp8_e4m3fn'], default='default')
    args = parser.parse_args()
    command = build_command(args.comfyui_directory, args.mode, args.precision)
    return subprocess.call(command, cwd=str(Path(args.comfyui_directory).resolve()))

if __name__ == "__main__":
    raise SystemExit(main())
