from unittest.mock import patch
from studio_startup_plan import startup


def test_verified_startup_requires_approval():
    plan = dict(status="CPU_PREVIEW_ONLY", live_backup_verified=True,
                backup_checks=dict(source=True, dependencies=True, git_bundle=True))
    with patch("studio_startup_plan.discover_verified_recovery_plan", return_value=plan) as verified, patch("studio_startup_plan.discover_recovery_plan") as lightweight, patch("studio_startup_plan.recover") as recover:
        result = startup(verify_archives=True)
        verified.assert_called_once_with()
        lightweight.assert_not_called()
        recover.assert_not_called()
        assert result["recovery_plan"] == plan
        assert result["status"] == "APPROVAL_REQUIRED"
        assert result["preview_ready"] is False
        assert result["real_generation_enabled"] is False


def test_default_does_not_hash():
    with patch("studio_startup_plan.discover_verified_recovery_plan") as verified, patch("studio_startup_plan.discover_recovery_plan", return_value={}) as lightweight:
        for value in (False, None, 1, "true"):
            startup(verify_archives=value)
        verified.assert_not_called()
        assert lightweight.call_count == 4


def test_verified_startup_still_requires_local_source():
    with patch("studio_startup_plan.discover_verified_recovery_plan", return_value={}), patch("studio_startup_plan.recover") as recover:
        result = startup(approved=True, verify_archives=True)
        assert result["status"] == "LOCAL_SOURCE_REQUIRED"
        recover.assert_not_called()


def test_verified_failed_backups_do_not_grant_permission():
    with patch("studio_startup_plan.discover_verified_recovery_plan", return_value=dict(live_backup_verified=False)), patch("studio_startup_plan.recover") as recover:
        result = startup(verify_archives=True)
        assert result["status"] == "APPROVAL_REQUIRED"
        assert result["preview_ready"] is False
        recover.assert_not_called()
