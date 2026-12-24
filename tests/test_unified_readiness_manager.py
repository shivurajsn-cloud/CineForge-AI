from unittest.mock import patch
from unified_readiness_manager import discover_readiness

def test_cpu_preview_preserved():
    with patch("unified_readiness_manager.discover_preflight", return_value={"status":"CPU_PREVIEW_ONLY"}), patch("unified_readiness_manager.verify_models", return_value={"model_integrity_verified":False}), patch("unified_readiness_manager.verify_dependency_archive", return_value={"archive_integrity_verified":True}), patch("unified_readiness_manager.probe_capacity", return_value={"capacity_estimate_passed":True}):
        result = discover_readiness()
    assert result["status"] == "CPU_PREVIEW_ONLY"
    assert result["next_action"] == "KEEP_EXISTING_PREVIEW"
    assert result["models"]["model_integrity_verified"] is False
    assert result["dependencies"]["archive_integrity_verified"] is True
    assert result["capacity"]["capacity_estimate_passed"] is True

def test_positive_evidence_never_authorizes_execution():
    with patch("unified_readiness_manager.discover_preflight", return_value={"status":"ADDITIONAL_VALIDATION_REQUIRED"}), patch("unified_readiness_manager.verify_models", return_value={"model_integrity_verified":True}), patch("unified_readiness_manager.verify_dependency_archive", return_value={"archive_integrity_verified":True}), patch("unified_readiness_manager.probe_capacity", return_value={"capacity_estimate_passed":True}):
        result = discover_readiness()
    assert result["status"] == "ADDITIONAL_VALIDATION_REQUIRED"
    assert result["read_only"] is True
    assert result["mock_only"] is True
    for key in ("recovery_allowed","execution_ready","recovery_executed","services_started","automatic_install_allowed","automatic_download_allowed","automatic_restart_allowed","overwrite_allowed","real_generation_enabled","dependencies_restored","target_capacity_verified"):
        assert result[key] is False

def test_probe_exception_fails_closed():
    with patch("unified_readiness_manager.discover_preflight", side_effect=OSError):
        result = discover_readiness()
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"
    assert result["execution_ready"] is False
