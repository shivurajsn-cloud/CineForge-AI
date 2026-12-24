from unittest.mock import patch
import pytest
from studio_startup_plan import startup

@pytest.mark.parametrize("status", ["CPU_PREVIEW_ONLY", "GPU_RECOVERY_REQUIRED", "ENGINE_IDENTITY_REVIEW", "MANUAL_REVIEW_REQUIRED"])
def test_state_only(status):
    with patch("studio_startup_plan.discover_state", return_value={"status": status}) as probe, patch("studio_startup_plan.recover") as recover, patch("studio_startup_plan.discover_preflight") as preflight, patch("studio_startup_plan.discover_verified_recovery_plan") as archives:
        result = startup(approved=True, source="/unused", verify_archives=True, preflight_only=True, state_only=True)
        assert result["status"] == "STATE_ONLY"
        assert result["recovery_state"]["status"] == status
        probe.assert_called_once_with()
        recover.assert_not_called()
        preflight.assert_not_called()
        archives.assert_not_called()
        for key in ("recovery_allowed", "recovery_executed", "execution_ready", "services_started", "real_generation_enabled", "automatic_startup_enabled", "overwrite_allowed"):
            assert result[key] is False

@pytest.mark.parametrize("value", [1, "true", None])
def test_invalid_state_only(value):
    with patch("studio_startup_plan.discover_state") as probe, patch("studio_startup_plan.recover") as recover:
        result = startup(approved=True, source="/unused", state_only=value)
        assert result["status"] == "STATE_REVIEW_REQUIRED"
        probe.assert_not_called()
        recover.assert_not_called()
