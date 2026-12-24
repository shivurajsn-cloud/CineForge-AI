import hashlib
from unittest.mock import patch
from model_integrity_manager import verify_models


def test_no_trusted_manifest():
    with patch("model_integrity_manager.TRUSTED_SHA256", {}):
        result = verify_models()
        assert result["model_integrity_verified"] is False
        assert set(result["model_checks"].values()) == {"TRUSTED_CHECKSUM_REQUIRED"}


def test_verified_fixture(tmp_path):
    data = b"model fixture"
    path = tmp_path / "models" / "fixture.safetensors"
    path.parent.mkdir()
    path.write_bytes(data)
    with patch("model_integrity_manager.MODELS", {"unet": ("fixture.safetensors", len(data))}), patch("model_integrity_manager.TRUSTED_SHA256", {"unet": hashlib.sha256(data).hexdigest()}):
        result = verify_models(tmp_path)
        assert result["model_integrity_verified"] is True
        assert result["recovery_allowed"] is False
        assert result["real_generation_enabled"] is False
        path.write_bytes(b"x" * len(data))
        assert verify_models(tmp_path)["model_integrity_verified"] is False
        path.unlink()
        assert verify_models(tmp_path)["model_integrity_verified"] is False


def test_invalid_digest():
    with patch("model_integrity_manager.TRUSTED_SHA256", {"unet": "invalid"}):
        assert verify_models()["model_checks"]["unet"] == "TRUSTED_CHECKSUM_REQUIRED"
