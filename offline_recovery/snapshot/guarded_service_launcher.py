
from pathlib import Path
import json
import service_startup_planner as planner

CONFIG = Path(__file__).parent / "service_config.json"

ALLOWED_SERVICES = (
    "comfyui",
    "backend",
    "studio"
)

def prepare_service_start(name, approved=False):

    if name not in ALLOWED_SERVICES:

        return {
            "status": "UNKNOWN_SERVICE",
            "launch_allowed": False
        }

    config = json.loads(CONFIG.read_text())

    required_locks = [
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
            for key in required_locks
        )
    ):

        return {
            "status": "UNSAFE_CONFIGURATION",
            "launch_allowed": False
        }

    service = config["services"][name]

    state = planner.plan_service(service)

    if state == "REUSE_EXISTING_SERVICE":

        return {
            "service": name,
            "status": "ALREADY_RUNNING",
            "launch_allowed": False,
            "restart_allowed": False
        }

    if state != "STARTUP_APPROVAL_REQUIRED":

        return {
            "service": name,
            "status": "STARTUP_BLOCKED",
            "reason": state,
            "launch_allowed": False
        }

    if approved is not True:

        return {
            "service": name,
            "status": "APPROVAL_REQUIRED",
            "launch_allowed": False
        }

    return {
        "service": name,
        "status": "STARTUP_PREPARED",
        "command": service["command"],
        "cwd": service["cwd"],
        "port": service["port"],
        "launch_allowed": False,
        "production_launch_locked": True,
        "real_generation_enabled": False
    }

def prepare_all_services(approved=False):

    plan = planner.build_startup_plan()

    if plan["decision"] == "MANUAL_REVIEW_REQUIRED":

        return {
            "status": "STARTUP_BLOCKED",
            "plan": plan,
            "launch_allowed": False
        }

    results = []

    for name in ALLOWED_SERVICES:

        results.append(
            prepare_service_start(
                name,
                approved=approved
            )
        )

    if all(
        item["status"] == "ALREADY_RUNNING"
        for item in results
    ):

        status = "ALL_SERVICES_REUSED"

    elif any(
        item["status"] in [
            "STARTUP_BLOCKED",
            "UNSAFE_CONFIGURATION",
            "UNKNOWN_SERVICE"
        ]
        for item in results
    ):

        status = "STARTUP_BLOCKED"

    elif any(
        item["status"] == "APPROVAL_REQUIRED"
        for item in results
    ):

        status = "APPROVAL_REQUIRED"

    else:

        status = "STARTUP_PLAN_PREPARED"

    return {
        "status": status,
        "services": results,
        "launch_allowed": False,
        "restart_allowed": False,
        "real_generation_enabled": False
    }
