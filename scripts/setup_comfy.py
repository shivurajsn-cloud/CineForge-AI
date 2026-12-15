import argparse
import subprocess
import sys
from pathlib import Path

def setup(root):
    root = Path(root).resolve()
    if not root.exists():
        subprocess.run(["git", "clone", "https://github.com/comfyanonymous/ComfyUI.git", str(root)], check=True)
    if not (root / "main.py").is_file() or not (root / "requirements.txt").is_file():
        raise ValueError("Invalid ComfyUI directory")
    env = root / ".cineforge-venv"
    subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(env)], check=True)
    python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    subprocess.run([str(python), "-m", "pip", "install", "-r", str(root / "requirements.txt")], check=True)
    subprocess.run([str(python), "-c", "import torch; print('CUDA available:', torch.cuda.is_available())"], check=True)
    print("Engine interpreter:", python)
    print("ComfyUI revision:", subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip())

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    if not args.install:
        parser.error("Explicit --install required")
    setup(args.root)
