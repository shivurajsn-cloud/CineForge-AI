"""Validate restored component paths and assemble an isolated runtime layout."""
from pathlib import Path
from recovery_execution_preflight import MODELS

SANDBOX = Path("/content/cineforge_recovery_tests")

def assemble_recovered_layout(report, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", layout_ready=False,
                  runtime_compatible=False, production_recovery_allowed=False,
                  overwrite_allowed=False, services_started=False,
                  real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        if report.get("status") != "ISOLATED_COMPONENTS_RESTORED":
            raise ValueError("RECOVERY_REQUIRED")
        root = SANDBOX.resolve(strict=True)
        if root != SANDBOX:
            raise ValueError("UNSAFE_SANDBOX")
        paths = {}
        for name, leaf in (("source", "ComfyUI"), ("dependencies", "site-packages"), ("models", "models")):
            path = Path(report["components"][name]["destination"])
            if (not path.is_absolute() or path.resolve(strict=True) != path
                    or not path.is_dir() or path.parent.parent != root or path.name != leaf):
                raise ValueError("UNSAFE_COMPONENT")
            paths[name] = path
        source = paths["source"]
        if not (source / "main.py").is_file():
            raise ValueError("SOURCE_MISSING")
        for relative, size in MODELS.values():
            link = paths["models"] / relative
            if not link.is_symlink() or not link.is_file() or link.stat().st_size != size:
                raise ValueError("MODEL_LINK_INVALID")
        target = source / "models"
        # Do not replace ComfyUI's existing models directory. Pass external
        # model paths to a future verified engine configuration instead.
        return dict(result, status="LAYOUT_REVIEW_REQUIRED", layout_ready=True,
                    source=str(source), site_packages=str(paths["dependencies"]),
                    external_models=str(paths["models"]), native_models=str(target),
                    next_action="VERIFY_RUNTIME_AND_CONFIGURE_EXTERNAL_MODEL_PATHS")
    except Exception:
        return dict(result, status="COMPONENT_PATH_REVIEW_REQUIRED")
