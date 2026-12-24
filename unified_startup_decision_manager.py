"""Read-only startup routing. Decisions never authorize execution."""
from automatic_recovery_state_manager import discover_state

LOCKS = (
    "app_ready", "recovery_allowed", "recovery_executed", "execution_ready",
    "identity_verified", "connection_applied", "services_started",
    "automatic_startup_enabled", "automatic_restart_allowed",
    "automatic_install_allowed", "automatic_download_allowed",
    "overwrite_allowed", "real_generation_enabled",
)
ROUTES = {
    "CPU_PREVIEW_ONLY": ("KEEP_EXISTING_PREVIEW", "VERIFY_EXISTING_PREVIEW"),
    "GPU_RECOVERY_REQUIRED": ("VERIFY_OFFLINE_RECOVERY_PLAN", "VERIFY_OFFLINE_RECOVERY_PLAN"),
    "ENGINE_IDENTITY_REVIEW": ("VERIFY_EXISTING_ENGINE", "VERIFY_EXISTING_ENGINE"),
    "MANUAL_REVIEW_REQUIRED": ("REVIEW_EVIDENCE", "REVIEW_EVIDENCE"),
}

def build_decision(state):
    result = dict(status="MANUAL_REVIEW_REQUIRED", next_action="REVIEW_EVIDENCE",
                  read_only=True, mock_only=True, preview_ready=False,
                  startup_allowed=False, approval_required=True)
    result.update({key: False for key in LOCKS})
    if not isinstance(state, dict):
        return result
    if state.get("read_only") is not True or state.get("mock_only") is not True:
        return result
    if not all(state.get(key) is False for key in LOCKS):
        return result
    status = state.get("status")
    if not isinstance(status, str) or status not in ROUTES:
        return result
    expected, action = ROUTES[status]
    if state.get("next_action") != expected:
        return result
    return dict(result, status=status, next_action=action)

def discover_startup_decision():
    try:
        return build_decision(discover_state())
    except Exception:
        return build_decision(None)
