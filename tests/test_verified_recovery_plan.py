from unittest.mock import patch
from automatic_recovery_planner import discover_verified_recovery_plan, ARCHIVES, LOCKS
from runtime_compatibility_manager import EXPECTED, plan_recovery
from backend_recovery_bridge import recovery_bridge_plan


def run_plan(gpu, checks):
    runtime = plan_recovery(dict(EXPECTED, gpu_available=gpu, probe_ok=True))
    with patch("backend_recovery_bridge.connection_plan", return_value={"status": "UNREACHABLE"}):
        backend = recovery_bridge_plan()
    with patch("automatic_recovery_planner.plan_recovery", return_value=runtime), patch("automatic_recovery_planner.recovery_bridge_plan", return_value=backend), patch("backup_integrity_manager.verify_backups", return_value=dict(backup_checks=checks, live_backup_verified=all(checks.values()))):
        return discover_verified_recovery_plan()


def test_verified_cpu_plan():
    result = run_plan(False, dict.fromkeys(ARCHIVES, True))
    assert result["status"] == "CPU_PREVIEW_ONLY"
    assert result["live_backup_verified"] is True
    assert result["backup_evidence_source"] == "local_sha256"


def test_verified_gpu_plan_stays_locked():
    result = run_plan(True, dict.fromkeys(ARCHIVES, True))
    assert result["status"] == "RECOVERY_APPROVAL_REVIEW_REQUIRED"
    assert result["live_backup_verified"] is True
    assert all(result[k] is False for k in LOCKS + ("recovery_allowed", "approval_granted", "connection_applied"))


def test_partial_evidence():
    result = run_plan(True, dict(source=True, dependencies=True, git_bundle=False))
    assert result["status"] == "BACKUP_VERIFICATION_REQUIRED"
    assert result["live_backup_verified"] is False


def test_verification_exception():
    with patch("backup_integrity_manager.verify_backups", side_effect=OSError):
        result = discover_verified_recovery_plan()
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"
    assert result["live_backup_verified"] is False
    assert result["recovery_allowed"] is False
