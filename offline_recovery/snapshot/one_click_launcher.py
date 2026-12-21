
from pathlib import Path
import hashlib
import json
import requests

ROOT = Path(__file__).parent

BACKUP = Path(
    "/content/drive/MyDrive/CineForge-AI/"
    "StartupManager/startup_9e66cb226153"
)

EXPECTED_MANIFEST_SHA = "cc9ae91ab95d5d5b1fac50d067daffa48b651a6150566320d5ed56aca0addea5"

def verify_integrity():

    data = (ROOT / "manifest_v6.json").read_bytes()

    if hashlib.sha256(data).hexdigest() != (
        EXPECTED_MANIFEST_SHA
    ):
        return False

    if data != (BACKUP / "manifest_v6.json").read_bytes():
        return False

    entries = json.loads(data)

    if len(entries) != 15:
        return False

    for entry in entries:

        name = entry["file"]

        if Path(name).name != name:
            return False

        local = ROOT / name
        backup = BACKUP / name

        if local.is_symlink() or backup.is_symlink():
            return False

        content = local.read_bytes()

        if (
            content != backup.read_bytes()
            or len(content) != entry["size_bytes"]
            or hashlib.sha256(content).hexdigest()
            != entry["sha256"]
        ):
            return False

    return True

def launch_app():

    result = {
        "app_ready": False,
        "studio_port": None,
        "services_started": False,
        "services_restarted": False,
        "automatic_startup_enabled": False,
        "real_generation_enabled": False
    }

    try:

        if not verify_integrity():

            result["status"] = "INTEGRITY_CHECK_FAILED"
            return result

        from runtime_detector import detect_runtime
        from service_verifier import verify_services
        from model_linker import plan_model_links
        from service_startup_planner import build_startup_plan
        from guarded_service_launcher import prepare_all_services

        runtime = detect_runtime()

        for key in [
            "drive_available",
            "recovery_available",
            "gpu_available",
            "source_available",
            "environment_available"
        ]:

            if runtime.get(key) is not True:

                result["status"] = "RUNTIME_NOT_READY"
                result["reason"] = key
                return result

        models = plan_model_links()

        if (
            models["decision"]
            != "REUSE_EXISTING_MODEL_LINKS"
            or len(models["models"]) != 3
        ):

            result["status"] = "MODEL_REVIEW_REQUIRED"
            return result

        plan = build_startup_plan()

        result["service_plan"] = plan["services"]

        if plan["decision"] != "REUSE_EXISTING_SERVICES":

            result["status"] = plan["decision"]
            return result

        verified = verify_services()

        if verified["verified"] is not True:

            result["status"] = "SERVICE_VERIFICATION_FAILED"
            return result

        prepared = prepare_all_services()

        if prepared["status"] != "ALL_SERVICES_REUSED":

            result["status"] = "SERVICE_REVIEW_REQUIRED"
            return result

        health = requests.get(
            "http://127.0.0.1:8765/api/health",
            timeout=10
        ).json()

        policy = requests.get(
            "http://127.0.0.1:8765/api/policy",
            timeout=10
        ).json()

        if (
            health.get("mode") != "mock_only"
            or health.get("generation_enabled") is not False
            or policy.get("real_generation_enabled") is not False
            or policy.get("offline_only") is not True
            or policy.get("automatic_restart_allowed") is not False
            or policy.get("automatic_download_allowed") is not False
            or policy.get("automatic_install_allowed") is not False
        ):

            result["status"] = "UNSAFE_BACKEND_POLICY"
            return result

        studio = requests.get(
            "http://127.0.0.1:7862/",
            timeout=10
        )

        if studio.status_code != 200:

            result["status"] = "STUDIO_UNAVAILABLE"
            return result

        result.update({
            "status": "APP_READY",
            "app_ready": True,
            "studio_port": 7862,
            "decision": "OPEN_EXISTING_STUDIO",
            "mock_only": True
        })

        return result

    except Exception as error:

        result["status"] = "LAUNCH_REVIEW_REQUIRED"
        result["error"] = str(error)

        return result

if __name__ == "__main__":

    result = launch_app()

    print(json.dumps(result, indent=2))

    raise SystemExit(
        0 if result["app_ready"] else 1
    )
