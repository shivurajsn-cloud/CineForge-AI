"""Create an exclusive ComfyUI external model configuration in a fresh sandbox."""
import json
from pathlib import Path
import tempfile
from recovered_component_layout import SANDBOX
from recovery_execution_preflight import MODELS
from backup_integrity_manager import DEFAULT_ROOT
from model_integrity_manager import verify_models

def configure_external_models(layout, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", configuration_created=False,
                  production_recovery_allowed=False, overwrite_allowed=False,
                  services_started=False, real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        if layout.get("status") != "LAYOUT_REVIEW_REQUIRED" or layout.get("layout_ready") is not True:
            raise ValueError("LAYOUT_REQUIRED")
        root = SANDBOX.resolve(strict=True)
        models = Path(layout["external_models"])
        if root != SANDBOX or models.resolve(strict=True) != models or models.parent.parent != root or models.name != "models" or not models.is_dir():
            raise ValueError("UNSAFE_MODELS_PATH")
        evidence = verify_models()
        if evidence.get("model_integrity_verified") is not True or evidence.get("model_checks") != dict.fromkeys(MODELS, "VERIFIED"):
            raise ValueError("MODEL_INTEGRITY_REQUIRED")
        drive = Path(DEFAULT_ROOT).resolve(strict=True) / "models"
        for relative, size in MODELS.values():
            link = models / relative
            expected = drive / relative
            if not link.is_symlink() or link.resolve(strict=True) != expected or link.stat().st_size != size:
                raise ValueError("MODEL_LINK_INVALID")
        workspace = Path(tempfile.mkdtemp(prefix="cineforge_config_", dir=root))
        config = workspace / "extra_model_paths.yaml"
        # JSON is a valid YAML mapping; avoid a dependency on PyYAML here.
        data = {"cineforge_offline": {"base_path": str(models),
                "diffusion_models": "diffusion_models",
                "text_encoders": "text_encoders", "vae": "vae"}}
        with config.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
        return dict(result, status="EXTERNAL_MODEL_CONFIG_CREATED",
                    configuration_created=True, configuration=str(config),
                    engine_arguments=["--extra-model-paths-config", str(config)])
    except Exception:
        return dict(result, status="EXTERNAL_MODEL_CONFIG_REVIEW_REQUIRED")
