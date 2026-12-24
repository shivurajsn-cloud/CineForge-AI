"""Approved model linking into a new sandbox, without loading model weights."""
from pathlib import Path
import tempfile
from model_integrity_manager import verify_models
from backup_integrity_manager import DEFAULT_ROOT
from recovery_execution_preflight import MODELS

SANDBOX = Path("/content/cineforge_recovery_tests")

def link_isolated_models(*, approved=False):
    result = dict(status="APPROVAL_REQUIRED", models_linked=False,
                  sandbox_only=True, overwrite_allowed=False,
                  model_download_allowed=False, production_recovery_allowed=False,
                  services_started=False, real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        if not SANDBOX.is_dir() or SANDBOX.resolve(strict=True) != SANDBOX:
            return dict(result, status="SANDBOX_REQUIRED")
        evidence = verify_models()
        if (evidence.get("model_integrity_verified") is not True
                or evidence.get("status") != "MODEL_INTEGRITY_VERIFIED"
                or evidence.get("model_checks") != dict.fromkeys(MODELS, "VERIFIED")):
            return dict(result, status="MODEL_REVIEW_REQUIRED")
        workspace = Path(tempfile.mkdtemp(prefix="cineforge_models_", dir=SANDBOX))
        destination = workspace / "models"
        for relative, size in MODELS.values():
            source = Path(DEFAULT_ROOT).resolve(strict=True) / "models" / relative
            target = destination / relative
            if source.resolve(strict=True) != source or not source.is_file() or source.stat().st_size != size:
                raise ValueError("SOURCE_CHANGED")
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.parent.resolve(strict=True).is_relative_to(workspace):
                raise ValueError("UNSAFE_TARGET")
            target.symlink_to(source)
            if not target.is_symlink() or target.resolve(strict=True) != source:
                raise ValueError("LINK_VERIFICATION_FAILED")
        return dict(result, status="ISOLATED_MODELS_LINKED", models_linked=True,
                    destination=str(destination), total_models=len(MODELS))
    except Exception:
        return dict(result, status="MODEL_REVIEW_REQUIRED")
