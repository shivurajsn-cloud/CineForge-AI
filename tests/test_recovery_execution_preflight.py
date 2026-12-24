from recovery_execution_preflight import build_preflight, MODELS, MIN_FREE_BYTES
from automatic_recovery_planner import LOCKS, ARCHIVES


def plan(**changes):
    result = dict(status="RECOVERY_APPROVAL_REVIEW_REQUIRED", read_only=True,
                  mock_only=True, recovery_allowed=False, approval_granted=False,
                  connection_applied=False, live_backup_verified=True,
                  backup_evidence_source="local_sha256",
                  backup_checks=dict.fromkeys(ARCHIVES, True),
                  **dict.fromkeys(LOCKS, False))
    result.update(changes)
    return result


def resources(**changes):
    result = dict(model_size_checks=dict.fromkeys(MODELS, True),
                  free_disk_bytes=MIN_FREE_BYTES)
    result.update(changes)
    return result


def test_cpu_preserved():
    assert build_preflight(plan(status="CPU_PREVIEW_ONLY"), {})["status"] == "CPU_PREVIEW_ONLY"


def test_caller_evidence_rejected():
    assert build_preflight(plan(backup_evidence_source="caller_supplied"), resources())["status"] == "BACKUP_VERIFICATION_REQUIRED"


def test_partial_backup_rejected():
    assert build_preflight(plan(backup_checks={"source": True}), resources())["status"] == "BACKUP_VERIFICATION_REQUIRED"


def test_insufficient_disk():
    assert build_preflight(plan(), resources(free_disk_bytes=MIN_FREE_BYTES-1))["status"] == "RESOURCE_REVIEW_REQUIRED"


def test_missing_model():
    assert build_preflight(plan(), resources(model_size_checks={"unet": True}))["status"] == "RESOURCE_REVIEW_REQUIRED"


def test_unsafe_plan():
    assert build_preflight(plan(recovery_allowed=True), resources())["status"] == "MANUAL_REVIEW_REQUIRED"


def test_resources_never_authorize_execution():
    result = build_preflight(plan(), resources())
    assert result["status"] == "ADDITIONAL_VALIDATION_REQUIRED"
    assert all(result[k] is False for k in LOCKS + ("recovery_allowed", "approval_granted", "execution_ready", "model_integrity_verified", "dependencies_restored"))


def test_unknown_disk():
    assert build_preflight(plan(), resources(free_disk_bytes=None))["status"] == "RESOURCE_REVIEW_REQUIRED"
