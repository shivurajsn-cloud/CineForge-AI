"""Prepare a bounded local test job; never submit to the engine."""
import hashlib
import json
from wan22_workflow import build_wan22_workflow

def prepare_test_job(prompt, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", submitted=False,
                  real_generation_enabled=False, paid_api_enabled=False)
    if approved is not True:
        return result
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt)>4000:
        return dict(result, status="INVALID_PROMPT")
    graph = build_wan22_workflow(
        "wan2.2_ti2v_5B_fp16.safetensors",
        "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        "wan2.2_vae.safetensors", prompt.strip())
    graph["6"]["inputs"].update(width=512, height=320, length=17, batch_size=1)
    graph["8"]["inputs"].update(seed=42, steps=12, cfg=5)
    graph["10"]["inputs"]["fps"] = 24
    payload = json.dumps({"prompt": graph}, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return dict(result, status="TEST_JOB_PREPARED", payload=payload,
                payload_sha256=digest, width=512, height=320, frames=17, fps=24)
