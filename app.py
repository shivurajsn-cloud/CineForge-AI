from pathlib import Path
from threading import Lock

engine_request_lock = Lock()
from fastapi.responses import FileResponse
from fastapi import FastAPI

app = FastAPI(title='CineForge AI', version='0.1.0')

@app.get('/')
def home():
    return {'app': 'CineForge AI', 'version': '0.1.0'}

@app.get('/api/health')
def health():
    return {'status': 'ok', 'generation_ready': False}

@app.get('/api/models')
def models():
    return [{'id': m, 'status': 'not_connected'} for m in ['wan-2.1', 'wan-2.2', 'framepack', 'ltx-video']]

@app.get('/studio', response_class=FileResponse)
def studio():
    return FileResponse(Path(__file__).resolve().parent / 'studio.html', media_type='text/html')

from comfy_client import connection_status

@app.get('/api/comfyui/health')
def comfyui_health():
    return connection_status()

from workflow_manager import runtime_info, available_nodes, job_status

@app.get('/api/comfyui/runtime')
def comfy_runtime():
    return runtime_info()

@app.get('/api/comfyui/nodes')
def comfy_nodes():
    return available_nodes()

@app.get('/api/comfyui/jobs/{job_id}')
def comfy_job(job_id: str):
    return job_status(job_id)

from typing import Literal
from pydantic import BaseModel, Field
from generation_modes import PRESETS
from generation_queue import submit_generation

class GenerationRequest(BaseModel):
    model: str
    prompt: str = Field(min_length=1, max_length=4000)
    mode: Literal['fast', 'balanced', 'quality'] | None = None
    style: Literal['original', 'realistic', 'cinematic'] = 'original'

@app.get('/api/generation/modes')
def generation_modes():
    return {"model": "wan-2.1", "modes": [
        {"id": name, "width": w, "height": h, "steps": steps,
         "frames": 81, "fps": 16, "experimental": name == "balanced"}
        for name, (w, h, steps) in PRESETS.items()
    ]}

@app.post('/api/generate')
def generate(request: GenerationRequest):
    if not generation_allowed(request.model):
        return {'status': 'blocked', 'reason': 'free_only_policy'}
    with engine_request_lock:
        plan = fallback_plan()
        if plan['status'] != 'local_candidate':
            return plan
        if request.style != 'original':
            if request.model != 'wan-2.1':
                return {'status': 'style_not_supported'}
            return submit_generation(request.model, request.prompt, request.mode, style=request.style)
        if request.mode is not None:
            if request.model != 'wan-2.1':
                return {'status': 'mode_not_supported'}
            return submit_generation(request.model, request.prompt, request.mode)
        if request.model == 'auto':
            return auto_generate(request.prompt)
        return submit_generation(request.model, request.prompt)

from video_outputs import video_outputs

@app.get('/api/comfyui/jobs/{job_id}/outputs')
def comfy_outputs(job_id: str):
    return video_outputs(job_id)

from video_delivery import deliver_video

@app.get('/api/comfyui/jobs/{job_id}/video/{index}')
def comfy_video(job_id: str, index: int, download: bool = False):
    return deliver_video(job_id, index, download)

from gpu_manager import gpu_plan

@app.get('/api/gpu/plan')
def gpu_plan_route():
    return gpu_plan()

from memory_manager import release_memory

@app.post('/api/gpu/release')
def release_gpu_memory():
    with engine_request_lock:
        return release_memory()

from model_selector import recommend_model

@app.get('/api/models/recommend')
def model_recommendation():
    return recommend_model()

from model_readiness import model_readiness

@app.get('/api/models/{model}/readiness')
def readiness(model: str):
    return model_readiness(model)

from model_readiness import weight_inventory

@app.get('/api/models/{model}/weights')
def model_weights(model: str):
    return weight_inventory(model)

from auto_generation import auto_generate

from gpu_provider import provider_status

@app.get('/api/gpu/provider')
def gpu_provider_route():
    return provider_status()

from credit_collector import credit_status

@app.get('/api/credits/status')
def credits_status_route():
    return credit_status()

from credit_credentials import credential_status

@app.get('/api/credits/accounts')
def credit_accounts():
    return credential_status()

from credit_scanner import scan_credit_policies

@app.get('/api/credits/scan')
def credit_scan():
    return scan_credit_policies()

from credit_claim import claim_preflight

@app.get('/api/credits/claim-preflight/{provider}')
def credit_claim_preflight(provider: str):
    return claim_preflight(provider)

from free_only import generation_allowed, spending_policy

@app.get('/api/spending-policy')
def spending_policy_route():
    return spending_policy()

from credit_expiry import expiry_review

@app.get('/api/credits/expiry')
def credit_expiry_route():
    return {"providers": expiry_review(credit_status()["providers"]), "live_checked": False}

from credit_selection import selection_plan

@app.get('/api/credits/selection')
def credit_selection_route():
    return selection_plan(credit_status()["providers"])

from free_fallback import fallback_plan, fallback_generate

@app.get('/api/gpu/fallback')
def gpu_fallback_plan():
    return fallback_plan()

@app.post('/api/gpu/fallback')
def gpu_fallback_generate(request: GenerationRequest):
    if request.style != 'original':
        return {'status': 'style_not_supported'}
    if request.mode is not None:
        return {"status": "mode_not_supported"}
    if request.model != "auto":
        return {"status": "blocked", "reason": "auto_model_required"}
    with engine_request_lock:
        return fallback_generate(request.prompt)

from smart_optimization import recommend_mode

@app.get('/api/generation/recommend')
def generation_recommendation(preference: Literal['speed', 'balanced', 'quality'] = 'speed'):
    with engine_request_lock:
        plan = fallback_plan()
        if plan['status'] != 'local_candidate':
            return {"status": "waiting", "mode": None, "generation_started": False,
                    "reason": "local_runtime_unavailable"}
        return recommend_mode(preference)

from prompt_enhancement import enhance_prompt
from negative_prompt import build_negative_prompt
from fastapi import HTTPException

class PromptPreviewRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    style: Literal['original', 'realistic', 'cinematic'] = 'original'

@app.post('/api/prompt/preview')
def prompt_preview(request: PromptPreviewRequest):
    try:
        return {'prompt': enhance_prompt(request.prompt, request.style),
                'negative_prompt': build_negative_prompt(request.style),
                'generation_started': False}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

from memory_optimization import memory_optimization_plan

@app.get('/api/gpu/optimization')
def gpu_optimization():
    with engine_request_lock:
        plan = fallback_plan()
        if plan['status'] != 'local_candidate':
            return {'status': 'waiting', 'reason': 'local_runtime_unavailable',
                    'applied': False, 'automatic_retry': False,
                    'memory_release_requested': False, 'memory_safety_verified': False}
        return memory_optimization_plan()

from hd_delivery import deliver_hd

@app.post('/api/comfyui/jobs/{job_id}/video/{index}/hd')
def hd_video(job_id: str, index: int):
    return deliver_hd(job_id, index)

from native_hd import native_hd_plan

@app.get('/api/generation/native-hd/eligibility')
def native_hd_eligibility():
    with engine_request_lock:
        plan = fallback_plan()
        if plan['status'] != 'local_candidate':
            return {**native_hd_plan({}), 'reason': 'local_runtime_unavailable'}
        return native_hd_plan(plan.get('gpu', {}))

import os
from fastapi import Request
from starlette.concurrency import run_in_threadpool
from reference_images import store_reference, MAX_BYTES

@app.post('/api/reference-images')
async def upload_reference_image(request: Request):
    # Explicit operator opt-in; this endpoint is intended for local studio use.
    if os.getenv('CINEFORGE_REFERENCE_UPLOAD_ENABLED') != '1':
        raise HTTPException(503, 'Reference upload disabled')
    if request.headers.get('content-type', '').split(';')[0].strip().lower() not in ('image/jpeg', 'image/png', 'image/webp'):
        raise HTTPException(415, 'Expected JPEG, PNG or WEBP image body')
    if request.headers.get('origin') and request.headers['origin'] != str(request.base_url).rstrip('/'):
        raise HTTPException(403, 'Cross-origin upload blocked')
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, 'Image exceeds 10 MiB')
        data.extend(chunk)
    root = Path(os.getenv('CINEFORGE_REFERENCE_DIR', str(Path.home() / '.cineforge' / 'references')))
    try:
        return await run_in_threadpool(store_reference, bytes(data), root)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except OSError as exc:
        raise HTTPException(503, 'Reference storage unavailable') from exc

from wan_i2v_plan import wan_i2v_readiness

@app.get('/api/image-to-video/wan/readiness')
def wan_image_readiness():
    with engine_request_lock:
        plan = fallback_plan()
        if plan['status'] != 'local_candidate':
            return {'status': 'waiting', 'reason': 'local_runtime_unavailable',
                    'model': 'wan-2.1-i2v', 'generation_enabled': False,
                    'weights_verified': False, 'workflow_verified': False,
                    'memory_safety_verified': False, 'download_started': False,
                    'paid_api_enabled': False}
        return wan_i2v_readiness()

from i2v_candidates import image_video_candidates

@app.get('/api/image-to-video/candidates')
def image_video_candidate_catalog():
    return image_video_candidates()

from ltx_readiness import ltx_workflow_readiness
from generation_queue import load_workflow

@app.get('/api/image-to-video/ltx/readiness')
def ltx_image_readiness():
    workflow = load_workflow('ltx-video')
    result = ltx_workflow_readiness(workflow)
    if not result['structure_valid']:
        return result
    with engine_request_lock:
        if fallback_plan()['status'] != 'local_candidate':
            return {**result, 'status': 'waiting', 'reason': 'local_runtime_unavailable'}
        return ltx_workflow_readiness(workflow, available_nodes())


from wan22_weights import wan22_weights_plan
from wan22_workflow import build_wan22_workflow

@app.get('/api/image-to-video/wan22/readiness')
def wan22_image_readiness():
    files = {e['folder']: e['filename'] for e in wan22_weights_plan()['files']}
    graph = build_wan22_workflow(files['diffusion_models'], files['text_encoders'],
                                 files['vae'], 'Readiness probe', image='reference.png')
    required = sorted({n['class_type'] for n in graph.values()})
    result = dict(model='wan-2.2', status='waiting', required_nodes=required,
                  missing_nodes=None, gpu=None, required_files=files,
                  weights_verified=False, memory_safety_verified=False,
                  workflow_verified=False, generation_enabled=False,
                  download_started=False, paid_api_enabled=False)
    with engine_request_lock:
        plan = fallback_plan()
        if plan.get('status') != 'local_candidate':
            return {**result, 'reason': 'local_runtime_unavailable'}
        result['gpu'] = plan.get('gpu')
        inventory = available_nodes()
        nodes = inventory.get('nodes') if isinstance(inventory, dict) else None
        if (not isinstance(inventory, dict) or inventory.get('status') != 'connected'
                or not isinstance(nodes, list) or not all(isinstance(n, str) for n in nodes)):
            return {**result, 'reason': 'node_inventory_unavailable'}
        missing = sorted(set(required) - set(nodes))
        return {**result, 'missing_nodes': missing,
                'status': 'missing_nodes' if missing else 'nodes_available',
                'reason': 'experimental_runtime_not_validated'}


from wan22_inventory import model_inventory as wan22_model_inventory
from workflow_manager import fetch_engine

@app.get('/api/image-to-video/wan22/weights')
def wan22_weights_inventory():
    with engine_request_lock:
        if fallback_plan().get('status') != 'local_candidate':
            return {**wan22_model_inventory(None), 'status': 'waiting',
                    'reason': 'local_runtime_unavailable'}
        return wan22_model_inventory(fetch_engine('/object_info'))


# Read-only backend discovery; does not alter existing generation policy.
from backend_status_api import router as backend_status_router
app.include_router(backend_status_router)


# Runtime compatibility reporting only; no recovery or generation actions.
from runtime_status_api import router as runtime_status_router
app.include_router(runtime_status_router)


# A trusted local launcher may attach a verified read-only session before serving.
# HTTP requests cannot create or start an engine session.
def attach_recovered_engine_session(application, session):
    from recovered_engine_session import ReadOnlyEngineSession
    if not isinstance(session, ReadOnlyEngineSession):
        raise TypeError("READ_ONLY_SESSION_REQUIRED")
    application.state.recovered_engine_session = session

@app.get('/api/backend/recovered-session')
def recovered_session_status(request: Request):
    result = dict(status="SESSION_NOT_ATTACHED", read_only=True,
                  connection_applied=False, real_generation_enabled=False)
    session = getattr(request.app.state, "recovered_engine_session", None)
    if session is None:
        return result
    try:
        queue = session.query("/queue")
        running = queue.get("queue_running")
        pending = queue.get("queue_pending")
        if not isinstance(running, list) or not isinstance(pending, list):
            raise ValueError("INVALID_QUEUE")
        return dict(result, status="READ_ONLY_SESSION_READY", connection_applied=True,
                    running_count=len(running), pending_count=len(pending))
    except Exception:
        return dict(result, status="SESSION_REVIEW_REQUIRED")


# Trusted local operator attachment only; no HTTP generation or recovery action.
def attach_verified_video_preview(application, execution, *, approved=False):
    from controlled_video_preview import create_video_preview
    if approved is not True:
        raise PermissionError("APPROVAL_REQUIRED")
    if getattr(application.state, "verified_video_preview_attached", False):
        raise RuntimeError("VIDEO_PREVIEW_ALREADY_ATTACHED")
    preview = create_video_preview(execution, approved=True)
    application.mount("/verified-preview", preview, name="verified_video_preview")
    application.state.verified_video_preview_attached = True

@app.get("/api/backend/verified-preview")
def verified_preview_status(request: Request):
    attached = getattr(request.app.state, "verified_video_preview_attached", False) is True
    return {"status": "VIDEO_PREVIEW_READY" if attached else "VIDEO_PREVIEW_NOT_ATTACHED",
            "preview_url": "/verified-preview/" if attached else None,
            "download_url": "/verified-preview/video?download=true" if attached else None,
            "read_only": True, "generation_started": False}
