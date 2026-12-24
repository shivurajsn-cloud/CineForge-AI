from unittest.mock import patch
from studio_startup_plan import startup


def test_preflight_never_launches_even_with_approval():
    report = dict(status="CPU_PREVIEW_ONLY", recovery_allowed=False)
    with patch("studio_startup_plan.discover_preflight", return_value=report) as probe, patch("studio_startup_plan.recover") as launch, patch("studio_startup_plan.discover_recovery_plan") as ordinary, patch("studio_startup_plan.discover_verified_recovery_plan") as verified:
        result = startup(approved=True, source="/example", verify_archives=True, preflight_only=True)
        probe.assert_called_once_with()
        launch.assert_not_called()
        ordinary.assert_not_called()
        verified.assert_not_called()
        assert result["status"] == "PREFLIGHT_ONLY"
        assert result["preflight"] == report
        assert all(result[k] is False for k in ("preview_ready", "recovery_allowed", "services_started", "real_generation_enabled", "automatic_download_allowed", "automatic_install_allowed", "automatic_restart_allowed", "overwrite_allowed"))


def test_invalid_preflight_flag_fails_closed():
    with patch("studio_startup_plan.discover_preflight") as probe, patch("studio_startup_plan.recover") as launch:
        for value in (None, 1, "true"):
            result = startup(approved=True, source="/example", preflight_only=value)
            assert result["status"] == "PREFLIGHT_REVIEW_REQUIRED"
        probe.assert_not_called()
        launch.assert_not_called()


def test_default_preserves_existing_planning():
    with patch("studio_startup_plan.discover_preflight") as probe, patch("studio_startup_plan.discover_recovery_plan", return_value={}) as ordinary:
        assert startup()["status"] == "APPROVAL_REQUIRED"
        ordinary.assert_called_once_with()
        probe.assert_not_called()
