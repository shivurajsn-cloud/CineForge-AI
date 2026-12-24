import pytest
import production_recovery_sequence as sequence

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_no_approval(monkeypatch, approval):
    def forbidden(**kwargs):
        pytest.fail("Unexpected recovery review")
    monkeypatch.setattr(sequence, "review_production_recovery", forbidden)
    result = sequence.build_recovery_sequence(approved=approval)
    assert result["status"] == "APPROVAL_REQUIRED"
    assert result["stages"] == []

def evidence():
    return dict(status="EXECUTOR_NOT_IMPLEMENTED",
                diagnostic_status="GPU_EVIDENCE_REVIEW_REQUIRED",
                production_recovery_allowed=False, execution_ready=False)

def test_ordered_pending_stages(monkeypatch):
    monkeypatch.setattr(sequence, "review_production_recovery", lambda **kwargs: evidence())
    result = sequence.build_recovery_sequence(approved=True)
    assert result["status"] == "SEQUENCE_REVIEW_REQUIRED"
    assert result["stages"] == [dict(name=name, status="PENDING") for name in sequence.STAGES]
    assert result["execution_ready"] is False
    assert result["services_started"] is False
    assert result["real_generation_enabled"] is False

@pytest.mark.parametrize("key,value", [
    ("production_recovery_allowed", True), ("execution_ready", True),
    ("execution_ready", None), ("production_recovery_allowed", 0),
    ("diagnostic_status", "CPU_PREVIEW_ONLY"), ("status", "READY")])
def test_invalid_evidence(monkeypatch, key, value):
    monkeypatch.setattr(sequence, "review_production_recovery", lambda **kwargs: dict(evidence(), **{key:value}))
    result = sequence.build_recovery_sequence(approved=True)
    assert result["status"] == "MANUAL_REVIEW_REQUIRED"
    assert result["stages"] == []
    assert result["production_recovery_allowed"] is False
