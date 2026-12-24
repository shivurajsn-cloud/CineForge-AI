"""Describe ordered recovery stages without executing them."""
from production_recovery_boundary import review_production_recovery

STAGES = ("verify_offline_backups", "restore_pinned_source",
          "restore_dependencies", "verify_runtime_imports",
          "verify_and_link_models", "verify_engine_identity",
          "verify_guarded_studio")

def build_recovery_sequence(*, approved=False):
    result = dict(status="APPROVAL_REQUIRED", stages=[], read_only=True,
                  mock_only=True, execution_ready=False,
                  production_recovery_allowed=False, real_generation_enabled=False,
                  overwrite_allowed=False, services_started=False)
    if approved is not True:
        return result
    try:
        evidence = review_production_recovery(approved=True)
        if (evidence.get("status") == "EXECUTOR_NOT_IMPLEMENTED"
                and evidence.get("diagnostic_status") == "GPU_EVIDENCE_REVIEW_REQUIRED"
                and evidence.get("production_recovery_allowed") is False
                and evidence.get("execution_ready") is False):
            return dict(result, status="SEQUENCE_REVIEW_REQUIRED",
                        stages=[dict(name=name, status="PENDING") for name in STAGES])
        return dict(result, status="MANUAL_REVIEW_REQUIRED")
    except Exception:
        return dict(result, status="MANUAL_REVIEW_REQUIRED")
