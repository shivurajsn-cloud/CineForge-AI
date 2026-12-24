"""Read-only resource preflight; never execute recovery."""
import shutil
import stat
from pathlib import Path
from automatic_recovery_planner import (
    ARCHIVES, LOCKS, safe_report, discover_verified_recovery_plan,
)
from backup_integrity_manager import DEFAULT_ROOT

# Conservative preliminary disk threshold, not an extraction size guarantee.
MIN_FREE_BYTES = 10 * 1024 ** 3
MODELS = {
    "unet": ("diffusion_models/wan2.2_ti2v_5B_fp16.safetensors", 9999658848),
    "text_encoder": ("text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors", 6735906897),
    "vae": ("vae/wan2.2_vae.safetensors", 1409400960),
}


def probe_resources(root=DEFAULT_ROOT, workspace="/content"):
    checks = {}
    for name, (relative, size) in MODELS.items():
        try:
            base = (Path(root) / "models").resolve(strict=True)
            path = base / relative
            info = path.stat()
            checks[name] = (path.resolve(strict=True) == path
                            and stat.S_ISREG(info.st_mode)
                            and info.st_size == size)
        except (OSError, ValueError, RuntimeError):
            checks[name] = False
    try:
        free = shutil.disk_usage(workspace).free
    except (OSError, ValueError):
        free = None
    return dict(model_size_checks=checks, free_disk_bytes=free)


def build_preflight(plan, resources):
    result = dict(status="MANUAL_REVIEW_REQUIRED", next_action="REVIEW_EVIDENCE",
                  read_only=True, mock_only=True, recovery_allowed=False,
                  approval_granted=False, connection_applied=False,
                  execution_ready=False, model_integrity_verified=False,
                  dependencies_restored=False, **dict.fromkeys(LOCKS, False))
    if not safe_report(plan, ("recovery_allowed", "approval_granted", "connection_applied")):
        return result
    if plan.get("status") == "CPU_PREVIEW_ONLY":
        return dict(result, status="CPU_PREVIEW_ONLY", next_action="KEEP_EXISTING_PREVIEW")
    if plan.get("status") != "RECOVERY_APPROVAL_REVIEW_REQUIRED":
        return result
    checks = plan.get("backup_checks")
    if not (plan.get("live_backup_verified") is True
            and plan.get("backup_evidence_source") == "local_sha256"
            and isinstance(checks, dict)
            and all(checks.get(k) is True for k in ARCHIVES)):
        return dict(result, status="BACKUP_VERIFICATION_REQUIRED", next_action="VERIFY_ARCHIVES")
    if not isinstance(resources, dict):
        return result
    models = resources.get("model_size_checks")
    free = resources.get("free_disk_bytes")
    model_ok = isinstance(models, dict) and all(models.get(k) is True for k in MODELS)
    disk_ok = type(free) is int and free >= MIN_FREE_BYTES
    result.update(model_size_checks_passed=model_ok, preliminary_disk_check_passed=disk_ok)
    if not model_ok or not disk_ok:
        return dict(result, status="RESOURCE_REVIEW_REQUIRED", next_action="REVIEW_MODELS_AND_DISK")
    return dict(result, status="ADDITIONAL_VALIDATION_REQUIRED",
                next_action="VERIFY_MODEL_INTEGRITY_DEPENDENCIES_AND_TARGET_CAPACITY")


def discover_preflight():
    try:
        return build_preflight(discover_verified_recovery_plan(), probe_resources())
    except Exception:
        return build_preflight(None, None)
