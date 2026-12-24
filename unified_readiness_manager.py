"""Aggregate diagnostic evidence only; never authorize recovery."""
from recovery_execution_preflight import discover_preflight
from model_integrity_manager import verify_models
from dependency_readiness_manager import verify_dependency_archive
from recovery_capacity_manager import probe_capacity

def discover_readiness(component_bytes=None):
    result = dict(status="ADDITIONAL_VALIDATION_REQUIRED", read_only=True,
                  mock_only=True, recovery_allowed=False, execution_ready=False,
                  recovery_executed=False, services_started=False,
                  automatic_install_allowed=False, automatic_download_allowed=False,
                  automatic_restart_allowed=False, overwrite_allowed=False,
                  real_generation_enabled=False, dependencies_restored=False,
                  target_capacity_verified=False)
    try:
        preflight = discover_preflight()
        models = verify_models()
        dependencies = verify_dependency_archive()
        capacity = probe_capacity(component_bytes)
        result.update(preflight=preflight, models=models, dependencies=dependencies,
                      capacity=capacity)
        if preflight.get("status") == "CPU_PREVIEW_ONLY":
            result.update(status="CPU_PREVIEW_ONLY", next_action="KEEP_EXISTING_PREVIEW")
        else:
            result["next_action"] = "REVIEW_MODEL_PROVENANCE_RUNTIME_AND_TARGET_CAPACITY"
    except Exception:
        result.update(status="MANUAL_REVIEW_REQUIRED", next_action="REVIEW_EVIDENCE")
    return result
