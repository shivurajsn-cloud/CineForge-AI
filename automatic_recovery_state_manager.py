"""Live diagnostic routing; historical checkpoints never authorize execution."""
from runtime_compatibility_manager import plan_recovery
from backend_connection_manager import connection_plan

def discover_state():
    result = dict(status="MANUAL_REVIEW_REQUIRED", next_action="REVIEW_EVIDENCE",
                  read_only=True, mock_only=True, app_ready=False,
                  recovery_allowed=False, recovery_executed=False,
                  execution_ready=False, identity_verified=False,
                  connection_applied=False, services_started=False,
                  automatic_startup_enabled=False, automatic_restart_allowed=False,
                  automatic_install_allowed=False, automatic_download_allowed=False,
                  overwrite_allowed=False, real_generation_enabled=False)
    try:
        runtime = plan_recovery()
        result["runtime_status"] = runtime["status"]
        if runtime["status"] == "CPU_PREVIEW_ONLY" and runtime.get("gpu_available") is False:
            result.update(status="CPU_PREVIEW_ONLY", next_action="KEEP_EXISTING_PREVIEW")
            return result
        if not (runtime["status"] == "RECOVERY_PREFLIGHT_REQUIRED"
                and runtime.get("runtime_compatible") is True
                and runtime.get("gpu_available") is True):
            return result
        engine = connection_plan()
        result["engine_status"] = engine["status"]
        if engine["status"] == "LOCAL_ENGINE_CANDIDATE":
            result.update(status="ENGINE_IDENTITY_REVIEW", next_action="VERIFY_EXISTING_ENGINE")
        elif engine["status"] == "UNREACHABLE":
            result.update(status="GPU_RECOVERY_REQUIRED", next_action="VERIFY_OFFLINE_RECOVERY_PLAN")
    except Exception:
        pass
    return result
