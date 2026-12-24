from unittest.mock import patch
from dependency_readiness_manager import verify_dependency_archive
from backup_integrity_manager import ARCHIVES

def test_dependency_archive_verified_without_restoration(tmp_path):
    with patch("dependency_readiness_manager._verify", return_value=True) as verify:
        result = verify_dependency_archive(tmp_path)
        verify.assert_called_once_with(tmp_path, *ARCHIVES["dependencies"])
    assert result["status"] == "DEPENDENCY_ARCHIVE_VERIFIED"
    assert result["archive_integrity_verified"] is True
    assert result["read_only"] is True
    assert result["mock_only"] is True
    for key in ("dependencies_restored", "dependency_runtime_compatible",
                "dependency_execution_ready", "recovery_allowed", "recovery_executed",
                "automatic_install_allowed", "automatic_download_allowed",
                "automatic_restart_allowed", "overwrite_allowed",
                "real_generation_enabled", "services_started"):
        assert result[key] is False

def test_missing_archive(tmp_path):
    result = verify_dependency_archive(tmp_path)
    assert result["status"] == "DEPENDENCY_ARCHIVE_REVIEW_REQUIRED"
    assert result["archive_integrity_verified"] is False
    assert result["dependency_execution_ready"] is False

def test_non_boolean_evidence(tmp_path):
    with patch("dependency_readiness_manager._verify", return_value=1):
        assert verify_dependency_archive(tmp_path)["archive_integrity_verified"] is False
