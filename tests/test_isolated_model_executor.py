import pytest
import isolated_model_executor as executor

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_unapproved(monkeypatch, approval):
    def forbidden():
        pytest.fail("Unexpected model verification")
    monkeypatch.setattr(executor, "verify_models", forbidden)
    assert executor.link_isolated_models(approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("valid", [True, False])
def test_linking(monkeypatch, tmp_path, valid):
    root = tmp_path / "drive"
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    models = {"unet": ("diffusion_models/test.bin", 3),
              "vae": ("vae/test.bin", 3),
              "text_encoder": ("text_encoders/test.bin", 3)}
    for relative, size in models.values():
        path = root / "models" / relative
        path.parent.mkdir(parents=True)
        path.write_bytes(b"abc")
    monkeypatch.setattr(executor, "SANDBOX", sandbox)
    monkeypatch.setattr(executor, "DEFAULT_ROOT", root)
    monkeypatch.setattr(executor, "MODELS", models)
    monkeypatch.setattr(executor, "verify_models", lambda: dict(
        model_integrity_verified=valid, status="MODEL_INTEGRITY_VERIFIED",
        model_checks=dict.fromkeys(models, "VERIFIED")))
    result = executor.link_isolated_models(approved=True)
    assert result["production_recovery_allowed"] is False
    assert result["real_generation_enabled"] is False
    if valid:
        assert result["status"] == "ISOLATED_MODELS_LINKED"
        from pathlib import Path
        for relative, size in models.values():
            link = Path(result["destination"]) / relative
            assert link.is_symlink()
            assert link.resolve() == root / "models" / relative
    else:
        assert result["status"] == "MODEL_REVIEW_REQUIRED"
        assert not list(sandbox.iterdir())

def test_missing_sandbox(monkeypatch, tmp_path):
    monkeypatch.setattr(executor, "SANDBOX", tmp_path / "missing")
    assert executor.link_isolated_models(approved=True)["status"] == "SANDBOX_REQUIRED"
    assert not list(tmp_path.iterdir())
