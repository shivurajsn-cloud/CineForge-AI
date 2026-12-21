
from pathlib import Path
import hashlib
import json
import socket
import psutil

import one_click_launcher as launcher

ROOT = Path(__file__).parent

ORDER = ("comfyui", "backend", "studio")

PORTS = {
    "comfyui": 8188,
    "backend": 8765,
    "studio": 7862
}

EXPECTED_LAUNCHER_SHA = (
    "ae78ea567f91e61f0e0f2643fa6ec5a0b"
    "003b4684d32fe152c961e197cb344ff"
)

def prepare_offline_startup(approved=False):

    result = {
        "status": "STARTUP_BLOCKED",
        "missing_services": [],
        "reused_services": [],
        "startup_order": list(ORDER),
        "launch_allowed": False,
        "restart_allowed": False,
        "real_generation_enabled": False
    }

    if approved is not True:

        result["status"] = "APPROVAL_REQUIRED"
        return result

    try:

        launcher_data = (
            ROOT / "one_click_launcher.py"
        ).read_bytes()

        if hashlib.sha256(
            launcher_data
        ).hexdigest() != EXPECTED_LAUNCHER_SHA:

            result["status"] = "LAUNCHER_INTEGRITY_FAILED"
            return result

        if not launcher.verify_integrity():

            result["status"] = "INTEGRITY_CHECK_FAILED"
            return result

        from runtime_detector import detect_runtime
        from model_linker import plan_model_links
        from service_startup_planner import plan_service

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

        config = json.loads(
            (ROOT / "service_config.json").read_text()
        )

        locks = [
            "automatic_startup_enabled",
            "automatic_restart_allowed",
            "automatic_download_allowed",
            "automatic_install_allowed",
            "real_generation_enabled"
        ]

        if (
            config.get("mock_only") is not True
            or any(
                config.get(key) is not False
                for key in locks
            )
        ):

            result["status"] = "UNSAFE_CONFIGURATION"
            return result

        if tuple(config["startup_order"]) != ORDER:

            result["status"] = "INVALID_STARTUP_ORDER"
            return result

        if set(config["services"]) != set(ORDER):

            result["status"] = "INVALID_SERVICE_SET"
            return result

        for name in ORDER:

            service = config["services"][name]

            if service["port"] != PORTS[name]:

                result["status"] = "INVALID_SERVICE_PORT"
                return result

            state = plan_service(service)

            if state == "REUSE_EXISTING_SERVICE":

                result["reused_services"].append(name)

            elif state == "STARTUP_APPROVAL_REQUIRED":

                try:

                    with socket.socket() as sock:

                        sock.bind(
                            ("127.0.0.1", PORTS[name])
                        )

                except OSError:

                    result["status"] = "PORT_CONFLICT"
                    result["service"] = name
                    return result

                result["missing_services"].append(name)

            else:

                result["status"] = "SERVICE_REVIEW_REQUIRED"
                result["service"] = name
                result["reason"] = state
                return result

        if not result["missing_services"]:

            live = launcher.launch_app()

            if live.get("app_ready") is not True:

                result["status"] = "LIVE_POLICY_REVIEW_REQUIRED"
                return result

            result["status"] = "ALL_SERVICES_REUSED"

        else:

            result["status"] = "MISSING_SERVICES_PREPARED"

        return result

    except Exception as error:

        result["status"] = "STARTUP_REVIEW_REQUIRED"
        result["error"] = str(error)

        return result
