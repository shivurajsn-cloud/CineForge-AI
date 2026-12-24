import pytest
import offline_recovery_coordinator as coordinator

def decision(status="CPU_PREVIEW_ONLY", action="VERIFY_EXISTING_PREVIEW"):
    return dict(status=status, next_action=action, read_only=True, mock_only=True,
                startup_allowed=False, preview_ready=False, approval_required=True, **dict.fromkeys(coordinator.LOCKS, False))

def readiness():
    return dict(status="ADDITIONAL_VALIDATION_REQUIRED", read_only=True, mock_only=True,
                **dict.fromkeys(("recovery_allowed", "execution_ready", "recovery_executed",
                "services_started", "automatic_install_allowed", "automatic_download_allowed",
                "automatic_restart_allowed", "overwrite_allowed", "real_generation_enabled",
                "dependencies_restored", "target_capacity_verified"), False))

def locked(result):
    assert result["read_only"] is True
    assert result["mock_only"] is True
    assert result["startup_allowed"] is False
    assert result["approval_required"] is True
    assert result["preview_ready"] is False
    assert all(result[k] is False for k in coordinator.LOCKS)

@pytest.mark.parametrize("status,action,expected", [
    ("CPU_PREVIEW_ONLY", "VERIFY_EXISTING_PREVIEW", "CPU_PREVIEW_ONLY"),
    ("ENGINE_IDENTITY_REVIEW", "VERIFY_EXISTING_ENGINE", "ENGINE_IDENTITY_REVIEW"),
    ("MANUAL_REVIEW_REQUIRED", "REVIEW_EVIDENCE", "MANUAL_REVIEW_REQUIRED"),
    ("UNKNOWN", "START", "MANUAL_REVIEW_REQUIRED"),
    ("GPU_RECOVERY_REQUIRED", "START", "MANUAL_REVIEW_REQUIRED"),
])
def test_skip_expensive_checks(monkeypatch, status, action, expected):
    monkeypatch.setattr(coordinator, "discover_startup_decision", lambda: decision(status, action))
    def forbidden(*args):
        pytest.fail("Unexpected readiness probe")
    monkeypatch.setattr(coordinator, "discover_readiness", forbidden)
    result = coordinator.coordinate_recovery()
    locked(result)
    assert result["status"] == expected
    assert result["readiness_checked"] is False

@pytest.mark.parametrize("key", coordinator.LOCKS + ("startup_allowed",))
@pytest.mark.parametrize("value", [True, None, 0])
def test_unsafe_decision(monkeypatch, key, value):
    monkeypatch.setattr(coordinator, "discover_startup_decision",
        lambda: dict(decision("GPU_RECOVERY_REQUIRED", "VERIFY_OFFLINE_RECOVERY_PLAN"), **{key:value}))
    def forbidden(*args):
        pytest.fail("Unsafe decision reached readiness probe")
    monkeypatch.setattr(coordinator, "discover_readiness", forbidden)
    result = coordinator.coordinate_recovery()
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"

def gpu(monkeypatch):
    monkeypatch.setattr(coordinator, "discover_startup_decision",
        lambda: decision("GPU_RECOVERY_REQUIRED", "VERIFY_OFFLINE_RECOVERY_PLAN"))

def test_gpu_evidence_only(monkeypatch):
    gpu(monkeypatch)
    calls = []
    def probe(value):
        calls.append(value)
        return readiness()
    monkeypatch.setattr(coordinator, "discover_readiness", probe)
    estimates = {"source": 1024}
    result = coordinator.coordinate_recovery(estimates)
    locked(result)
    assert calls == [estimates]
    assert result["status"] == "GPU_EVIDENCE_REVIEW_REQUIRED"
    assert result["readiness_checked"] is True

@pytest.mark.parametrize("key", [k for k,v in readiness().items() if v is False])
@pytest.mark.parametrize("value", [True, None, 0])
def test_unsafe_readiness(monkeypatch, key, value):
    gpu(monkeypatch)
    monkeypatch.setattr(coordinator, "discover_readiness", lambda _: dict(readiness(), **{key:value}))
    result = coordinator.coordinate_recovery()
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"

@pytest.mark.parametrize("stage", ["discover_startup_decision", "discover_readiness"])
def test_probe_failure(monkeypatch, stage):
    gpu(monkeypatch)
    def fail(*args):
        raise RuntimeError("probe failed")
    monkeypatch.setattr(coordinator, stage, fail)
    result = coordinator.coordinate_recovery()
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"

@pytest.mark.parametrize("key,value", [
    ("approval_required", False), ("approval_required", None),
    ("approval_required", 1), ("preview_ready", True),
    ("preview_ready", None), ("preview_ready", 0),
])
def test_approval_and_preview_evidence(monkeypatch, key, value):
    monkeypatch.setattr(coordinator, "discover_startup_decision",
        lambda: dict(decision("GPU_RECOVERY_REQUIRED", "VERIFY_OFFLINE_RECOVERY_PLAN"), **{key:value}))
    def forbidden(*args):
        pytest.fail("Invalid approval evidence reached readiness")
    monkeypatch.setattr(coordinator, "discover_readiness", forbidden)
    result = coordinator.coordinate_recovery()
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"
