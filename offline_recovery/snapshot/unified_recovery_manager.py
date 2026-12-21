
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parent

BACKUP = Path(
    "/content/drive/MyDrive/CineForge-AI/"
    "StartupManager/startup_9e66cb226153"
)

PINNED = {
    "unified_recovery_planner.py":
        "7fe18f8b4ab5e744076682633fe8113cc356c0492cbd5dc5df4632ea042aa80c",

    "guarded_app_recovery.py":
        "31070314cb9fceeedaef4d25481ab312d734a0bd36d1bdd7dadda69690551d87",

    "cineforge_app_launcher.py":
        "84ed9ac899d3d5b8e4c131f68145ec8802adfd35198a01258d7e2942c0963104"
}

def verify_components():

    for name, expected in PINNED.items():

        for folder in (ROOT, BACKUP):

            path = folder / name

            if not path.is_file() or path.is_symlink():
                return False

            actual = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

            if actual != expected:
                return False

    return True


def manage_recovery():

    result = {
        "project": "CineForge AI",
        "mode": "guarded_offline_recovery",
        "app_ready": False,
        "recovery_required": False,
        "recovery_executed": False,
        "services_started": False,
        "services_restarted": False,
        "overwrite_allowed": False,
        "automatic_install_allowed": False,
        "automatic_download_allowed": False,
        "real_generation_enabled": False,
        "mock_only": True
    }

    try:

        if not verify_components():

            result["status"] = "INTEGRITY_CHECK_FAILED"
            return result

        from unified_recovery_planner import (
            build_recovery_plan
        )

        plan = build_recovery_plan()

        result["recovery_plan"] = plan

        status = plan.get("status")

        if status == "DRIVE_REQUIRED":

            result["status"] = "DRIVE_REQUIRED"
            return result

        if status == "MANUAL_REVIEW_REQUIRED":

            result["status"] = status
            return result

        if status == "RECOVERY_APPROVAL_REQUIRED":

            result["status"] = status
            result["recovery_required"] = True
            return result

        if status != (
            "EXISTING_COMPONENTS_VERIFICATION_REQUIRED"
        ):

            result["status"] = "UNKNOWN_RECOVERY_STATE"
            return result

        from cineforge_app_launcher import (
            open_cineforge
        )

        application = open_cineforge(
            approved=False
        )

        result["application"] = application

        if (
            application.get("app_ready") is True
            and application.get("mock_only") is True
            and application.get(
                "real_generation_enabled"
            ) is False
        ):

            result["status"] = "APP_READY"
            result["app_ready"] = True
            result["studio_port"] = 7862

        else:

            result["status"] = application.get(
                "status",
                "STARTUP_REVIEW_REQUIRED"
            )

        return result

    except Exception as error:

        result["status"] = "RECOVERY_REVIEW_REQUIRED"
        result["error"] = str(error)

        return result


if __name__ == "__main__":

    import json

    print(json.dumps(
        manage_recovery(),
        indent=2
    ))
