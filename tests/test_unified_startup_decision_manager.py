import pytest
import unified_startup_decision_manager as manager

def valid(status="CPU_PREVIEW_ONLY", action="KEEP_EXISTING_PREVIEW"):
    return dict(status=status, next_action=action, read_only=True, mock_only=True,
                **{key: False for key in manager.LOCKS})

def locked(result):
    assert result["read_only"] is True
    assert result["mock_only"] is True
    assert result["approval_required"] is True
    assert result["startup_allowed"] is False
    assert result["preview_ready"] is False
    assert all(result[key] is False for key in manager.LOCKS)

@pytest.mark.parametrize("status,action,expected", [
    ("CPU_PREVIEW_ONLY", "KEEP_EXISTING_PREVIEW", "VERIFY_EXISTING_PREVIEW"),
    ("GPU_RECOVERY_REQUIRED", "VERIFY_OFFLINE_RECOVERY_PLAN", "VERIFY_OFFLINE_RECOVERY_PLAN"),
    ("ENGINE_IDENTITY_REVIEW", "VERIFY_EXISTING_ENGINE", "VERIFY_EXISTING_ENGINE"),
    ("MANUAL_REVIEW_REQUIRED", "REVIEW_EVIDENCE", "REVIEW_EVIDENCE"),
])
def test_valid_routes(status, action, expected):
    result = manager.build_decision(valid(status, action))
    locked(result)
    assert result["status"] == status
    assert result["next_action"] == expected

@pytest.mark.parametrize("key", manager.LOCKS)
@pytest.mark.parametrize("value", [True, None, 0, "false"])
def test_invalid_locks(key, value):
    result = manager.build_decision(dict(valid(), **{key: value}))
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"

@pytest.mark.parametrize("key", manager.LOCKS)
def test_missing_lock(key):
    state = valid()
    del state[key]
    result = manager.build_decision(state)
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"

@pytest.mark.parametrize("state", [None, [], {}, valid("UNKNOWN"), valid([], "x"),
    valid(action="START_ENGINE"), dict(valid(), read_only=False),
    dict(valid(), mock_only=1)])
def test_invalid_state(state):
    result = manager.build_decision(state)
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"

def test_discovery_failure(monkeypatch):
    def fail():
        raise RuntimeError("probe failed")
    monkeypatch.setattr(manager, "discover_state", fail)
    result = manager.discover_startup_decision()
    locked(result)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"

def test_fresh_discovery(monkeypatch):
    states = iter([valid(), valid("GPU_RECOVERY_REQUIRED", "VERIFY_OFFLINE_RECOVERY_PLAN")])
    monkeypatch.setattr(manager, "discover_state", lambda: next(states))
    assert manager.discover_startup_decision()["next_action"] == "VERIFY_EXISTING_PREVIEW"
    assert manager.discover_startup_decision()["next_action"] == "VERIFY_OFFLINE_RECOVERY_PLAN"
