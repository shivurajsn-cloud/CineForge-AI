from unittest.mock import patch
import pytest
from automatic_recovery_state_manager import discover_state

@pytest.mark.parametrize("runtime,engine,expected", [
    (dict(status="CPU_PREVIEW_ONLY", gpu_available=False), None, "CPU_PREVIEW_ONLY"),
    (dict(status="RECOVERY_PREFLIGHT_REQUIRED", gpu_available=True, runtime_compatible=True), "UNREACHABLE", "GPU_RECOVERY_REQUIRED"),
    (dict(status="RECOVERY_PREFLIGHT_REQUIRED", gpu_available=True, runtime_compatible=True), "LOCAL_ENGINE_CANDIDATE", "ENGINE_IDENTITY_REVIEW"),
    (dict(status="RECOVERY_PREFLIGHT_REQUIRED", gpu_available=True, runtime_compatible=True), "INVALID_RESPONSE", "MANUAL_REVIEW_REQUIRED"),
    (dict(status="INCOMPATIBLE_RUNTIME"), None, "MANUAL_REVIEW_REQUIRED"),
    (dict(status="RECOVERY_PREFLIGHT_REQUIRED", gpu_available=True, runtime_compatible=1), None, "MANUAL_REVIEW_REQUIRED"),
])
def test_routing(runtime, engine, expected):
    with patch("automatic_recovery_state_manager.plan_recovery", return_value=runtime), patch("automatic_recovery_state_manager.connection_plan", return_value={"status": engine}) as probe:
        result = discover_state()
        assert result["status"] == expected
        if engine is None:
            probe.assert_not_called()
        assert result["read_only"] is True
        assert result["mock_only"] is True
        for key in ("app_ready", "recovery_allowed", "recovery_executed", "execution_ready", "identity_verified", "connection_applied", "services_started", "automatic_startup_enabled", "automatic_restart_allowed", "automatic_install_allowed", "automatic_download_allowed", "overwrite_allowed", "real_generation_enabled"):
            assert result[key] is False

def test_probe_failure():
    with patch("automatic_recovery_state_manager.plan_recovery", side_effect=RuntimeError):
        result = discover_state()
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"
    assert result["recovery_allowed"] is False
    assert result["real_generation_enabled"] is False
