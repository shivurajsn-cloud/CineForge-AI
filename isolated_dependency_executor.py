"""Restore pinned offline dependencies into a fresh sandbox; never import them."""
from pathlib import Path
import tempfile
from offline_recovery.snapshot import guarded_dependency_recovery as dependencies

def restore_isolated_dependencies(*, approved=False):
    result = dict(status="APPROVAL_REQUIRED", dependencies_restored=False,
                  runtime_compatible=False, sandbox_only=True,
                  production_recovery_allowed=False, overwrite_allowed=False,
                  services_started=False, real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        root = dependencies.SANDBOX
        if not root.is_dir() or root.resolve(strict=True) != root:
            return dict(result, status="SANDBOX_REQUIRED")
        workspace = Path(tempfile.mkdtemp(prefix="cineforge_deps_", dir=root))
        destination = workspace / "site-packages"
        report = dependencies.restore_dependencies(destination, approved=True)
        if not (report.get("status") == "RECOVERY_COMPLETE"
                and report.get("sandbox_only") is True
                and report.get("overwrite_allowed") is False
                and report.get("real_generation_enabled") is False
                and type(report.get("restored")) is int
                and report["restored"] == dependencies.EXPECTED_FILES
                and type(report.get("reused")) is int and report["reused"] == 0
                and destination.is_dir() and destination.resolve(strict=True) == destination):
            return dict(result, status="DEPENDENCY_REVIEW_REQUIRED")
        return dict(result, status="ISOLATED_DEPENDENCIES_RESTORED",
                    dependencies_restored=True, destination=str(destination))
    except Exception:
        return dict(result, status="DEPENDENCY_REVIEW_REQUIRED")
