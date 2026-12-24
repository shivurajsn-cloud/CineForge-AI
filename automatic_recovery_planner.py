"""Planning only: no filesystem writes, service startup or recovery execution."""
from runtime_compatibility_manager import plan_recovery, EXPECTED
from backend_recovery_bridge import recovery_bridge_plan

ARCHIVES = ("source", "dependencies", "git_bundle")
LOCKS = ("recovery_executed", "services_started", "automatic_startup_enabled",
         "automatic_restart_allowed", "automatic_install_allowed",
         "automatic_download_allowed", "overwrite_allowed", "real_generation_enabled")


def safe_report(report, extra):
    return (isinstance(report, dict) and report.get("read_only") is True
            and report.get("mock_only") is True
            and all(report.get(k) is False for k in LOCKS + extra))


def build_recovery_plan(runtime, backend, backup_checks=None):
    """Backup checks are caller-supplied evidence, not live archive attestation."""
    checks = {k: isinstance(backup_checks, dict) and backup_checks.get(k) is True
              for k in ARCHIVES}
    result = dict(status="MANUAL_REVIEW_REQUIRED", next_action="REVIEW_EVIDENCE",
                  backup_checks=checks, backup_evidence_source="caller_supplied",
                  live_backup_verified=False, read_only=True, mock_only=True,
                  recovery_allowed=False, connection_applied=False,
                  approval_granted=False, **dict.fromkeys(LOCKS, False))
    if not (safe_report(runtime, ("recovery_allowed",))
            and safe_report(backend, ("connection_applied", "identity_verified", "app_ready"))):
        return result
    if backend.get("status") == "IDENTITY_VERIFICATION_REQUIRED":
        return dict(result, status="EXISTING_ENGINE_REVIEW_REQUIRED",
                    next_action="VERIFY_EXISTING_ENGINE")
    if backend.get("status") != "RECOVERY_PREFLIGHT_REQUIRED":
        return result
    if runtime.get("status") == "CPU_PREVIEW_ONLY" and runtime.get("gpu_available") is False and runtime.get("runtime_compatible") is False:
        return dict(result, status="CPU_PREVIEW_ONLY", next_action="KEEP_EXISTING_PREVIEW")
    if runtime.get("status") != "RECOVERY_PREFLIGHT_REQUIRED":
        return dict(result, status="RUNTIME_REVIEW_REQUIRED", next_action="REVIEW_RUNTIME")
    compatibility = runtime.get("checks")
    if not (runtime.get("runtime_compatible") is True and runtime.get("gpu_available") is True
            and isinstance(compatibility, dict)
            and all(compatibility.get(k) is True for k in EXPECTED)):
        return result
    if not all(checks.values()):
        return dict(result, status="BACKUP_VERIFICATION_REQUIRED", next_action="VERIFY_ARCHIVES")
    return dict(result, status="RECOVERY_APPROVAL_REVIEW_REQUIRED",
                next_action="REVERIFY_LIVE_BACKUPS_AND_REQUEST_APPROVAL")


def discover_recovery_plan():
    """Never reuse historical backup checks as current evidence."""
    try:
        return build_recovery_plan(plan_recovery(), recovery_bridge_plan())
    except Exception:
        return build_recovery_plan(None, None)


def discover_verified_recovery_plan():
    """Hash pinned local archives on demand; never authorize execution."""
    from backup_integrity_manager import verify_backups
    try:
        evidence = verify_backups()
        checks = evidence["backup_checks"]
        result = build_recovery_plan(plan_recovery(), recovery_bridge_plan(), checks)
        return dict(result, backup_evidence_source="local_sha256",
                    live_backup_verified=all(result["backup_checks"].values())
                    and evidence.get("live_backup_verified") is True)
    except Exception:
        return build_recovery_plan(None, None)
