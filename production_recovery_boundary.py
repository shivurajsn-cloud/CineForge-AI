"""Production recovery approval boundary. No execution capability is exposed."""
from offline_recovery_coordinator import coordinate_recovery
from unified_startup_decision_manager import LOCKS

def review_production_recovery(*, approved=False, component_bytes=None):
    result = dict(status="APPROVAL_REQUIRED", read_only=True, mock_only=True,
                  execution_ready=False, startup_allowed=False,
                  production_recovery_allowed=False, approval_required=True)
    result.update(dict.fromkeys(LOCKS, False))
    if approved is not True:
        return result
    try:
        evidence = coordinate_recovery(component_bytes)
        if not (isinstance(evidence, dict)
                and evidence.get("read_only") is True
                and evidence.get("mock_only") is True
                and evidence.get("startup_allowed") is False
                and evidence.get("approval_required") is True
                and all(evidence.get(k) is False for k in LOCKS)):
            return dict(result, status="MANUAL_REVIEW_REQUIRED")
        return dict(result, status="EXECUTOR_NOT_IMPLEMENTED",
                    diagnostic_status=evidence.get("status"))
    except Exception:
        return dict(result, status="MANUAL_REVIEW_REQUIRED")
