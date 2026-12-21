
from pathlib import Path
import json

ROOT = Path("/content/ComfyUI_Stable")
DRIVE = Path("/content/drive/MyDrive/CineForge-AI")

COMPONENTS = {

    "comfyui_source": {
        "target": ROOT / "main.py",
        "backup": DRIVE / "SourceRecovery"
            / "20261220_101521_fffbccf1"
            / "comfyui_source.tar.gz"
    },

    "python_environment": {
        "target": ROOT
            / ".cineforge-stable-env-8721754e"
            / "bin/python",
        "backup": DRIVE / "DependencyRecovery"
            / "20261220_101943_2c6faf47"
            / "isolated_packages.tar.gz"
    },

    "engine_registry": {
        "target": ROOT / "cineforge_registry"
            / "20261219_133754_18b341"
            / "engine_registry.json",
        "backup": DRIVE / "Registry"
            / "20261219_133754_18b341"
    },

    "backend": {
        "target": ROOT / "cineforge_backend"
            / "20261219_135901_2e12dc74"
            / "job_controller.py",
        "backup": DRIVE / "Backend"
            / "20261219_135901_2e12dc74"
    },

    "api": {
        "target": ROOT / "cineforge_api"
            / "api_0057357bba9e"
            / "guarded_api.py",
        "backup": DRIVE / "API"
            / "api_0057357bba9e"
    },

    "studio": {
        "target": ROOT / "cineforge_studio"
            / "studio_3fa0506c8ebe"
            / "studio_server_v2.py",
        "backup": DRIVE / "Studio"
            / "studio_3fa0506c8ebe"
    },

    "startup_manager": {
        "target": ROOT / "cineforge_startup"
            / "startup_9e66cb226153"
            / "cineforge_app_launcher.py",
        "backup": DRIVE / "StartupCheckpoints"
            / "StartupManager_20261220_115027_9dc0f4a5"
    }
}

def inspect_component(target, backup):

    target = Path(target)
    backup = Path(backup)

    if not backup.exists():

        return "BACKUP_MISSING"

    if target.is_file():

        return "PRESENT_VERIFICATION_REQUIRED"

    if target.exists() or target.is_symlink():

        return "TARGET_CONFLICT"

    return "RECOVERY_REQUIRED"

def build_recovery_plan():

    result = {
        "status": "RECOVERY_PLAN_READY",
        "components": {},
        "present": [],
        "missing": [],
        "blocked": [],
        "planning_only": True,
        "recovery_allowed": False,
        "overwrite_allowed": False,
        "automatic_install_allowed": False,
        "automatic_download_allowed": False,
        "restart_allowed": False,
        "real_generation_enabled": False
    }

    if not DRIVE.is_dir():

        result["status"] = "DRIVE_REQUIRED"

        return result

    for name, item in COMPONENTS.items():

        state = inspect_component(
            item["target"],
            item["backup"]
        )

        result["components"][name] = {
            "target": str(item["target"]),
            "backup": str(item["backup"]),
            "status": state
        }

        if state == "PRESENT_VERIFICATION_REQUIRED":

            result["present"].append(name)

        elif state == "RECOVERY_REQUIRED":

            result["missing"].append(name)

        else:

            result["blocked"].append(name)

    if result["blocked"]:

        result["status"] = "MANUAL_REVIEW_REQUIRED"

    elif result["missing"]:

        result["status"] = "RECOVERY_APPROVAL_REQUIRED"

    else:

        result["status"] = (
            "EXISTING_COMPONENTS_VERIFICATION_REQUIRED"
        )

    return result

if __name__ == "__main__":

    print(json.dumps(
        build_recovery_plan(),
        indent=2
    ))
