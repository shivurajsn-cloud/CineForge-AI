import pytest
import production_recovery_boundary as boundary

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_no_implicit_approval(monkeypatch, approval):
    def forbidden(*args):
        pytest.fail("Unapproved probe")
    monkeypatch.setattr(boundary, "coordinate_recovery", forbidden)
    assert boundary.review_production_recovery(approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("unsafe", [False, True])
def test_execution_remains_locked(monkeypatch, unsafe):
    evidence = dict(status="GPU_EVIDENCE_REVIEW_REQUIRED", read_only=True,
                    mock_only=True, startup_allowed=False, approval_required=True,
                    **dict.fromkeys(boundary.LOCKS, False))
    evidence["recovery_allowed"] = unsafe
    monkeypatch.setattr(boundary, "coordinate_recovery", lambda _: evidence)
    result = boundary.review_production_recovery(approved=True)
    assert result["status"] == ("MANUAL_REVIEW_REQUIRED" if unsafe else "EXECUTOR_NOT_IMPLEMENTED")
    assert result["production_recovery_allowed"] is False
    assert result["execution_ready"] is False
    assert all(result[k] is False for k in boundary.LOCKS)
