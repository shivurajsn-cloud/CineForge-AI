"""Explicitly approved, isolated source restoration; never start an engine."""
from pathlib import Path
import tempfile
from offline_recovery.snapshot import guarded_source_recovery as source

def restore_isolated_source(*, approved=False):
    result = dict(status="APPROVAL_REQUIRED", source_restored=False,
                  sandbox_only=True, production_recovery_allowed=False,
                  overwrite_allowed=False, services_started=False,
                  real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        root = source.SANDBOX
        if not root.is_dir() or root.resolve(strict=True) != root:
            return dict(result, status="SANDBOX_REQUIRED")
        source.verify_backup()
        workspace = Path(tempfile.mkdtemp(prefix="cineforge_source_", dir=root))
        destination = workspace / "ComfyUI"
        report = source.restore_source(destination, approved=True)
        if (report.get("status") != "RECOVERY_COMPLETE"
                or report.get("source_restored") is not True
                or report.get("overwrite_allowed") is not False
                or report.get("network_clone_allowed") is not False
                or report.get("revision") != source.REVISION
                or report.get("destination") != str(destination)):
            return dict(result, status="SOURCE_REVIEW_REQUIRED")
        source.verify_source(destination)
        return dict(result, status="ISOLATED_SOURCE_RESTORED",
                    source_restored=True, destination=str(destination),
                    revision=source.REVISION)
    except Exception:
        return dict(result, status="SOURCE_REVIEW_REQUIRED")
