"""Read-only evidence evaluation. No network, file access or job submission."""
import math

def evaluate_preflight(runtime, weights, schema, queue):
    runtime = runtime if isinstance(runtime, dict) else {}
    weights = weights if isinstance(weights, dict) else {}
    schema = schema if isinstance(schema, dict) else {}
    queue = queue if isinstance(queue, dict) else {}
    gpu = runtime.get("gpu")
    free = gpu.get("free_gib") if isinstance(gpu, dict) else None
    # Advisory floor only, not a measured safe allocation budget.
    memory_reported = type(free) in (int, float) and math.isfinite(free) and free > 0
    memory_floor_gib = 8
    files = weights.get("files")
    from wan22_weights import wan22_weights_plan
    expected = {e["filename"] for e in wan22_weights_plan()["files"]}
    checks = {
        "free_local_runtime_candidate": runtime.get("status") == "local_candidate",
        "gpu_memory_reported": memory_reported,
        "experimental_memory_floor_met": memory_reported and free >= memory_floor_gib,
        "files_match_configured_hashes": isinstance(files, list) and len(files) == len(expected)
            and all(isinstance(f, dict) and isinstance(f.get("filename"), str)
                    and f.get("verified") is True for f in files)
            and {f["filename"] for f in files} == expected and weights.get("pending_bytes") == 0,
        "partial_schema_match": schema.get("status") == "partial_schema_match" and schema.get("issues") == [],
        "queue_reported_idle": queue.get("status") == "connected"
            and isinstance(queue.get("data"), dict)
            and queue["data"].get("queue_running") == []
            and queue["data"].get("queue_pending") == [],
    }
    blockers = [key for key, passed in checks.items() if not passed]
    blockers += ["independent_publisher_metadata_verification_required",
                 "full_workflow_validation_required", "operator_approved_gpu_test_required"]
    return {"status": "blocked", "checks": checks, "blockers": blockers,
            "experimental_memory_floor_gib": memory_floor_gib,
            "generation_enabled": False, "generation_started": False,
            "memory_safety_verified": False, "t4_verified": False,
            "paid_api_enabled": False, "download_started": False}
