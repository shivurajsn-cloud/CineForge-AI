import json
import os
from pathlib import Path
import httpx
from generation_modes import apply_mode
from prompt_enhancement import enhance_prompt
from negative_prompt import build_negative_prompt

MODELS = {"wan-2.1", "wan-2.2", "framepack", "ltx-video"}

def load_workflow(model):
    if model not in MODELS:
        return None
    path = Path(__file__).resolve().parent / "workflows" / (model + ".json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) and data else None
    except (OSError, ValueError):
        return None

def submit_generation(model, prompt, mode=None, style='original'):
    if model not in MODELS or not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 4000:
        return {"status": "invalid_request"}
    workflow = load_workflow(model)
    if workflow is None:
        return {"status": "workflow_not_available"}
    if mode is not None:
        if model != "wan-2.1":
            return {"status": "mode_not_supported"}
        try:
            workflow = apply_mode(workflow, mode)
        except (ValueError, TypeError, AttributeError):
            return {"status": "invalid_mode_or_workflow"}
    if style != "original":
        if model != "wan-2.1":
            return {"status": "style_not_supported"}
        try:
            prompt = enhance_prompt(prompt, style)
            sampler = workflow["8"]
            negative = workflow["5"]
            if (sampler["class_type"] != "KSampler"
                    or sampler["inputs"]["negative"] != ["5", 0]
                    or negative["class_type"] != "CLIPTextEncode"):
                return {"status": "invalid_workflow"}
            negative["inputs"]["text"] = build_negative_prompt(style, negative["inputs"]["text"])
        except (ValueError, KeyError, TypeError, AttributeError):
            return {"status": "invalid_style_or_workflow"}
    # Templates must designate a text input with this exact placeholder.
    count = 0
    for node in workflow.values():
        if isinstance(node, dict) and isinstance(node.get("inputs"), dict):
            for key, value in node["inputs"].items():
                if value == "__CINEFORGE_PROMPT__":
                    node["inputs"][key] = prompt
                    count += 1
    if count != 1:
        return {"status": "invalid_workflow"}
    base = os.getenv("COMFYUI_URL", "").strip().rstrip("/")
    if not base:
        return {"status": "not_configured"}
    try:
        response = httpx.post(base + "/prompt", json={"prompt": workflow}, timeout=15, follow_redirects=False)
        response.raise_for_status()
        data = response.json()
        job_id = data.get("prompt_id") if isinstance(data, dict) else None
        if not isinstance(job_id, str) or not job_id:
            return {"status": "invalid_response"}
        return {"status": "queued", "job_id": job_id}
    except (httpx.HTTPError, ValueError):
        return {"status": "submission_unconfirmed"}
