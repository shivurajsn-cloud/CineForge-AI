# Colab runtime preflight

Choose Runtime > Change runtime type > GPU in Google Colab.
Run the following in a notebook cell:

    !git clone https://github.com/shivurajsn-cloud/CineForge-AI.git /content/CineForge-AI
    %cd /content/CineForge-AI
    !python scripts/check_runtime.py

If the repository already exists, use git pull instead of cloning.
Check CUDA availability, device name, VRAM and disk before installing models.
This does not install ComfyUI or download weights. GPU allocation is not guaranteed.
Keep the backend and ComfyUI on loopback; do not expose unauthenticated services.
