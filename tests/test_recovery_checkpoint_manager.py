import json
import pytest
from recovery_checkpoint_manager import save_checkpoint

REV = "a" * 40
STATE = {"status": "GPU_RECOVERY_REQUIRED", "real_generation_enabled": True}

def test_historical_only(tmp_path):
    a = save_checkpoint(STATE, REV, approved=True, root=tmp_path)
    b = save_checkpoint(STATE, REV, approved=True, root=tmp_path)
    assert a != b
    data = json.loads(a.read_text())
    assert data["historical_only"] is True
    assert data["live_verification_required"] is True
    assert data["historical_status"] == STATE["status"]
    for key in ("recovery_allowed", "execution_ready", "real_generation_enabled", "services_started"):
        assert data[key] is False

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(tmp_path, approval):
    with pytest.raises(PermissionError):
        save_checkpoint(STATE, REV, approved=approval, root=tmp_path)
    assert not list(tmp_path.iterdir())

@pytest.mark.parametrize("state,revision", [({"status":"READY"}, REV), (STATE, "../bad")])
def test_invalid(tmp_path, state, revision):
    with pytest.raises(ValueError):
        save_checkpoint(state, revision, approved=True, root=tmp_path)
    assert not list(tmp_path.iterdir())

def test_symlink_root(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError):
        save_checkpoint(STATE, REV, approved=True, root=alias)
    assert not list(target.iterdir())
