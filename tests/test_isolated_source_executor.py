import pytest
import isolated_source_executor as executor

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_unapproved(monkeypatch, approval):
    def forbidden():
        pytest.fail("Unexpected backup access")
    monkeypatch.setattr(executor.source, "verify_backup", forbidden)
    assert executor.restore_isolated_source(approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("valid", [True, False])
def test_isolated_restore(monkeypatch, tmp_path, valid):
    monkeypatch.setattr(executor.source, "SANDBOX", tmp_path)
    monkeypatch.setattr(executor.source, "verify_backup", lambda: True)
    checked = []
    monkeypatch.setattr(executor.source, "verify_source", lambda path: checked.append(path))
    def restore(path, approved=False):
        assert approved is True
        assert path.parent.parent == tmp_path
        assert not path.exists()
        return dict(status="RECOVERY_COMPLETE", source_restored=True,
                    overwrite_allowed=False, network_clone_allowed=False,
                    revision=executor.source.REVISION if valid else "wrong",
                    destination=str(path))
    monkeypatch.setattr(executor.source, "restore_source", restore)
    result = executor.restore_isolated_source(approved=True)
    assert result["status"] == ("ISOLATED_SOURCE_RESTORED" if valid else "SOURCE_REVIEW_REQUIRED")
    assert len(checked) == int(valid)
    assert result["production_recovery_allowed"] is False
    assert result["services_started"] is False

def test_missing_sandbox(monkeypatch, tmp_path):
    monkeypatch.setattr(executor.source, "SANDBOX", tmp_path / "missing")
    assert executor.restore_isolated_source(approved=True)["status"] == "SANDBOX_REQUIRED"
    assert not list(tmp_path.iterdir())
