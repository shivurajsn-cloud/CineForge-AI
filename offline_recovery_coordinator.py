"""Read-only offline recovery coordination; no restoration or service startup."""
from unified_startup_decision_manager import discover_startup_decision, LOCKS
from unified_readiness_manager import discover_readiness

def coordinate_recovery(component_bytes=None):
    result = dict(status="MANUAL_REVIEW_REQUIRED", next_action="REVIEW_EVIDENCE",
                  read_only=True, mock_only=True, startup_allowed=False,
                  approval_required=True, readiness_checked=False,
                  preview_ready=False)
    result.update(dict.fromkeys(LOCKS, False))
    try:
        decision = discover_startup_decision()
        if not (isinstance(decision, dict)
                and decision.get("read_only") is True
                and decision.get("mock_only") is True
                and decision.get("startup_allowed") is False
                and decision.get("preview_ready") is False
                and decision.get("approval_required") is True
                and all(decision.get(k) is False for k in LOCKS)):
            return result
        status = decision.get("status")
        action = decision.get("next_action")
        if status == "CPU_PREVIEW_ONLY" and action == "VERIFY_EXISTING_PREVIEW":
            return dict(result, status=status, next_action=action)
        if status == "ENGINE_IDENTITY_REVIEW" and action == "VERIFY_EXISTING_ENGINE":
            return dict(result, status=status, next_action=action)
        if status != "GPU_RECOVERY_REQUIRED" or action != "VERIFY_OFFLINE_RECOVERY_PLAN":
            return result
        readiness = discover_readiness(component_bytes)
        result["readiness_checked"] = True
        required = ("recovery_allowed", "execution_ready", "recovery_executed",
                    "services_started", "automatic_install_allowed",
                    "automatic_download_allowed", "automatic_restart_allowed",
                    "overwrite_allowed", "real_generation_enabled",
                    "dependencies_restored", "target_capacity_verified")
        if not (isinstance(readiness, dict)
                and readiness.get("read_only") is True
                and readiness.get("mock_only") is True
                and all(readiness.get(k) is False for k in required)):
            return result
        if readiness.get("status") != "ADDITIONAL_VALIDATION_REQUIRED":
            return result
        return dict(result, status="GPU_EVIDENCE_REVIEW_REQUIRED",
                    next_action="REVIEW_OFFLINE_READINESS_EVIDENCE",
                    readiness=readiness)
    except Exception:
        return result
