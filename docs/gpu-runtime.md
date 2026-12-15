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

## Experimental weight precision

Default precision remains unchanged. If the installed ComfyUI version supports
the flag and the selected model and hardware are compatible, opt in with:

    python launch_comfy.py /path/to/ComfyUI --mode low_vram --precision fp8_e4m3fn

This requests FP8 diffusion-model weight storage, not guaranteed FP8 computation.
It does not install or convert model files on disk. Older GPUs such as Tesla T4
lack native FP8 tensor operations. Compatibility, quality, speed and memory use
must be measured with a real workflow. Remove the precision option if unsupported.
