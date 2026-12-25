import json
from pathlib import Path
import pytest
import recovered_external_model_config as config

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    assert config.configure_external_models(None, approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "integrity", "link", "outside"])
def test_configuration(monkeypatch, tmp_path, fault):
    root = tmp_path / "sandbox"
    models = root / "workspace" / "models"
    models.mkdir(parents=True)
    drive = tmp_path / "drive"
    weights = drive / "models" / "vae" / "test.bin"
    weights.parent.mkdir(parents=True)
    weights.write_bytes(b"abc")
    link = models / "vae" / "test.bin"
    link.parent.mkdir()
    if fault != "link":
        link.symlink_to(weights)
    monkeypatch.setattr(config, "SANDBOX", root)
    monkeypatch.setattr(config, "DEFAULT_ROOT", drive)
    monkeypatch.setattr(config, "MODELS", {"vae": ("vae/test.bin", 3)})
    monkeypatch.setattr(config, "verify_models", lambda: dict(
        model_integrity_verified=fault != "integrity", model_checks={"vae":"VERIFIED"}))
    layout = dict(status="LAYOUT_REVIEW_REQUIRED", layout_ready=True,
        external_models=str(tmp_path if fault == "outside" else models))
    result = config.configure_external_models(layout, approved=True)
    assert result["configuration_created"] is (fault is None)
    assert result["services_started"] is False
    assert result["real_generation_enabled"] is False
    if fault is None:
        path = Path(result["configuration"])
        assert json.loads(path.read_text())["cineforge_offline"]["base_path"] == str(models)
        assert result["engine_arguments"] == ["--extra-model-paths-config", str(path)]
        second = config.configure_external_models(layout, approved=True)
        assert second["configuration"] != str(path)
        assert path.is_file()
    else:
        assert result["status"] == "EXTERNAL_MODEL_CONFIG_REVIEW_REQUIRED"
    assert weights.read_bytes() == b"abc"
