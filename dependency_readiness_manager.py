"""Read-only dependency archive evidence; never restore or install packages."""
from backup_integrity_manager import DEFAULT_ROOT, ARCHIVES, _verify

def verify_dependency_archive(root=DEFAULT_ROOT):
    relative, expected = ARCHIVES["dependencies"]
    verified = _verify(root, relative, expected) is True
    return dict(
        status="DEPENDENCY_ARCHIVE_VERIFIED" if verified else "DEPENDENCY_ARCHIVE_REVIEW_REQUIRED",
        archive_integrity_verified=verified,
        archive_evidence_source="pinned_local_sha256",
        dependencies_restored=False,
        dependency_runtime_compatible=False,
        dependency_execution_ready=False,
        read_only=True,
        mock_only=True,
        recovery_allowed=False,
        recovery_executed=False,
        automatic_install_allowed=False,
        automatic_download_allowed=False,
        automatic_restart_allowed=False,
        overwrite_allowed=False,
        real_generation_enabled=False,
        services_started=False,
    )
