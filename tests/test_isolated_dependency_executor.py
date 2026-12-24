import pytest
import isolated_dependency_executor as executor

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_unapproved(monkeypatch, approval):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected extraction")
    monkeypatch.setattr(executor.dependencies, "restore_dependencies", forbidden)
    assert executor.restore_isolated_dependencies(approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("change", [{}, {"restored": 0}, {"reused": 1},
    {"overwrite_allowed": True}, {"sandbox_only": False},
    {"real_generation_enabled": True}, {"status": "FAILED"}])
def test_restore_report(monkeypatch, tmp_path, change):
    monkeypatch.setattr(executor.dependencies, "SANDBOX", tmp_path)
    def restore(path, approved=False):
        assert approved is True
        assert path.parent.parent == tmp_path
        assert not path.exists()
        path.mkdir()
        report = dict(status="RECOVERY_COMPLETE", sandbox_only=True,
            overwrite_allowed=False, real_generation_enabled=False,
            restored=executor.dependencies.EXPECTED_FILES, reused=0)
        report.update(change)
        return report
    monkeypatch.setattr(executor.dependencies, "restore_dependencies", restore)
    result = executor.restore_isolated_dependencies(approved=True)
    assert result["status"] == ("DEPENDENCY_REVIEW_REQUIRED" if change else "ISOLATED_DEPENDENCIES_RESTORED")
    assert result["runtime_compatible"] is False
    assert result["production_recovery_allowed"] is False
    assert result["services_started"] is False

def test_missing_sandbox(monkeypatch, tmp_path):
    monkeypatch.setattr(executor.dependencies, "SANDBOX", tmp_path / "missing")
    assert executor.restore_isolated_dependencies(approved=True)["status"] == "SANDBOX_REQUIRED"
    assert not list(tmp_path.iterdir())
