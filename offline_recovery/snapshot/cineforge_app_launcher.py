
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).parent

BACKUP = Path(
    "/content/drive/MyDrive/CineForge-AI/"
    "StartupManager/startup_9e66cb226153"
)

EXPECTED = {
    "one_click_launcher.py":
        "ae78ea567f91e61f0e0f2643fa6ec5a0b"
        "003b4684d32fe152c961e197cb344ff",

    "offline_startup_controller.py":
        "d0cc219cb8e74d3146a713a452ace9742"
        "1c17b61db80e303f7dcd196bae2f1ce",

    "guarded_process_executor.py":
        "4565561ee3bac7d99125c3ba119df1365"
        "f06246677dbcb736b76e23a6a007fff"
}

def verify_launch_components():

    for name, expected in EXPECTED.items():

        local = ROOT / name
        backup = BACKUP / name

        if (
            not local.is_file()
            or not backup.is_file()
            or local.is_symlink()
            or backup.is_symlink()
        ):
            return False

        data = local.read_bytes()

        if (
            hashlib.sha256(data).hexdigest() != expected
            or data != backup.read_bytes()
        ):
            return False

    return True

def open_cineforge(approved=False):

    result = {
        "status": "APP_LAUNCH_BLOCKED",
        "app_ready": False,
        "studio_port": None,
        "started": [],
        "reused": [],
        "real_generation_enabled": False,
        "restart_allowed": False
    }

    try:

        if not verify_launch_components():

            result["status"] = "INTEGRITY_CHECK_FAILED"
            return result

        import one_click_launcher as launcher

        if not launcher.verify_integrity():

            result["status"] = "MANIFEST_CHECK_FAILED"
            return result

        existing = launcher.launch_app()

        if existing.get("app_ready") is True:

            result.update({
                "status": "APP_READY",
                "app_ready": True,
                "studio_port": 7862,
                "reused": [
                    "comfyui",
                    "backend",
                    "studio"
                ],
                "launch_mode": "EXISTING_SERVICES",
                "mock_only": True
            })

            return result

        if existing.get("status") != (
            "STARTUP_APPROVAL_REQUIRED"
        ):

            result["status"] = existing.get(
                "status",
                "MANUAL_REVIEW_REQUIRED"
            )

            result["details"] = existing

            return result

        if approved is not True:

            result["status"] = "APPROVAL_REQUIRED"
            return result

        import guarded_process_executor as executor

        execution = executor.execute_startup(
            approved=True
        )

        result["execution"] = execution

        result["started"] = execution.get(
            "started", []
        )

        result["reused"] = execution.get(
            "reused", []
        )

        if execution.get("app_ready") is not True:

            result["status"] = execution["status"]
            return result

        final = launcher.launch_app()

        if final.get("app_ready") is not True:

            result["status"] = "FINAL_VERIFICATION_FAILED"
            return result

        result.update({
            "status": "APP_READY",
            "app_ready": True,
            "studio_port": 7862,
            "launch_mode": "GUARDED_STARTUP",
            "mock_only": True
        })

        return result

    except Exception as error:

        result["status"] = "APP_LAUNCH_REVIEW_REQUIRED"
        result["error"] = str(error)

        return result

if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--approve-missing-services",
        action="store_true"
    )

    args = parser.parse_args()

    result = open_cineforge(
        approved=args.approve_missing_services
    )

    print(json.dumps(result, indent=2))

    raise SystemExit(
        0 if result["app_ready"] else 1
    )
