# GPU runtime

Install ComfyUI and its dependencies separately in a compatible Python environment.
From the CineForge directory, using that environment, run:

    python launch_comfy.py /path/to/ComfyUI --mode low_vram

In a second terminal with CineForge dependencies installed:

    COMFYUI_URL=http://127.0.0.1:8188 python -m uvicorn app:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000/studio locally.

The launcher defaults to low VRAM mode. Balanced and high VRAM modes are explicit alternatives.
ComfyUI manages model placement and offloading; CineForge does not dynamically change
these startup flags or guarantee memory savings. Check the installed ComfyUI version's
CLI support. Model weights and API workflow templates must be installed separately.
Do not expose these unauthenticated prototype services publicly.
