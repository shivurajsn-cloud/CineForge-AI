"""Preliminary live readiness evidence; does not authorize or submit generation."""
import json
from controlled_wan22_job import prepare_test_job
from recovered_engine_session import ReadOnlyEngineSession
from recovered_gpu_capacity import review_gpu_capacity
from model_integrity_manager import verify_models
from recovery_execution_preflight import MODELS
from wan22_inventory import model_inventory

def check_generation_readiness(session, prompt, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", preliminary_ready=False,
                  real_generation_enabled=False, submitted=False)
    if approved is not True:
        return result
    stage = "session"
    try:
        if not isinstance(session, ReadOnlyEngineSession):
            raise ValueError("SESSION_REQUIRED")
        stage = "job"
        job = prepare_test_job(prompt, approved=True)
        if job.get("status") != "TEST_JOB_PREPARED":
            raise ValueError("INVALID_JOB")
        stage = "models"
        integrity = verify_models()
        if integrity.get("model_integrity_verified") is not True or integrity.get("model_checks") != dict.fromkeys(MODELS, "VERIFIED"):
            raise ValueError("MODEL_REVIEW_REQUIRED")
        stage = "nodes"
        nodes = session.query("/object_info")
        graph = json.loads(job["payload"])["prompt"]
        if not all(isinstance(nodes.get(node["class_type"]), dict) for node in graph.values()):
            raise ValueError("MISSING_NODES")
        inventory = model_inventory({"status":"connected", "data":nodes})
        if inventory.get("status") != "advertised_files_available":
            raise ValueError("MODEL_INVENTORY_REQUIRED")
        stage = "gpu"
        stats = session.query("/system_stats")
        devices = stats.get("devices")
        if not isinstance(devices, list) or len(devices)!=1 or not isinstance(devices[0], dict):
            raise ValueError("DEVICE_REVIEW_REQUIRED")
        device = devices[0]
        capacity = review_gpu_capacity(dict(gpu_available=device.get("type")=="cuda",
            total_bytes=device.get("vram_total"), free_bytes=device.get("vram_free")))
        if capacity.get("preliminary_capacity_passed") is not True:
            raise ValueError("GPU_REVIEW_REQUIRED")
        stage = "queue"
        queue = session.query("/queue")
        if queue.get("queue_running") != [] or queue.get("queue_pending") != []:
            raise ValueError("QUEUE_NOT_EMPTY")
        return dict(result, status="PRELIMINARY_GENERATION_READINESS_ACCEPTED",
                    preliminary_ready=True, payload_sha256=job["payload_sha256"], gpu=capacity)
    except Exception:
        return dict(result, status="GENERATION_READINESS_REVIEW_REQUIRED", failed_stage=stage)
