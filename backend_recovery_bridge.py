"""Read-only routing between backend discovery and recovery review.

No recovery modules are executed here. A candidate is not a verified engine.
"""
from backend_connection_manager import connection_plan


def recovery_bridge_plan():
    discovery = connection_plan()
    result = {
        "status": "MANUAL_REVIEW_REQUIRED",
        "next_action": "REVIEW_CONFIGURATION",
        "discovery_status": discovery.get("status"),
        "app_ready": False,
        "identity_verified": False,
        "read_only": True,
        "mock_only": True,
        "recovery_executed": False,
        "connection_applied": False,
        "services_started": False,
        "automatic_startup_enabled": False,
        "automatic_restart_allowed": False,
        "automatic_install_allowed": False,
        "automatic_download_allowed": False,
        "overwrite_allowed": False,
        "real_generation_enabled": False,
    }
    status = discovery.get("status")
    if status == "LOCAL_ENGINE_CANDIDATE":
        result.update(status="IDENTITY_VERIFICATION_REQUIRED",
                      next_action="VERIFY_EXISTING_ENGINE")
    elif status == "UNREACHABLE":
        result.update(status="RECOVERY_PREFLIGHT_REQUIRED",
                      next_action="REVIEW_OFFLINE_RECOVERY_PLAN")
    elif status == "INVALID_RESPONSE":
        result.update(status="ENGINE_RESPONSE_REVIEW_REQUIRED",
                      next_action="REVIEW_LOCAL_SERVICE")
    return result
