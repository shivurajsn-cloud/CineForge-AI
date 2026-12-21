
from pathlib import Path
import json
import psutil
import requests
import os

CONFIG = Path(__file__).parent / "service_config.json"

def plan_service(service):

    for key in ["required_file", "python"]:

        if not Path(service[key]).is_file():
            return "RECOVERY_REQUIRED"

    if not Path(service["cwd"]).is_dir():
        return "RECOVERY_REQUIRED"

    if not os.access(service["python"], os.X_OK):
        return "RECOVERY_REQUIRED"

    port = service["port"]

    listeners = [
        item
        for item in psutil.net_connections(kind="inet")
        if item.status == psutil.CONN_LISTEN
        and item.laddr.port == port
    ]

    if not listeners:

        return "STARTUP_APPROVAL_REQUIRED"

    if (
        len(listeners) != 1
        or not listeners[0].pid
        or listeners[0].laddr.ip != "127.0.0.1"
    ):

        return "PORT_CONFLICT"

    try:

        process = psutil.Process(listeners[0].pid)

        if (
            process.cmdline() != service["command"]
            or Path(process.cwd()).resolve()
            != Path(service["cwd"]).resolve()
        ):

            return "PROCESS_IDENTITY_CONFLICT"

        response = requests.get(
            f"http://127.0.0.1:{port}"
            + service["endpoint"],
            timeout=5
        )

        if response.status_code != 200:

            return "SERVICE_UNHEALTHY"

        return "REUSE_EXISTING_SERVICE"

    except Exception:

        return "MANUAL_REVIEW_REQUIRED"

def build_startup_plan():

    config = json.loads(CONFIG.read_text())

    results = {}

    for name in config["startup_order"]:

        results[name] = plan_service(
            config["services"][name]
        )

    states = list(results.values())

    if all(
        state == "REUSE_EXISTING_SERVICE"
        for state in states
    ):

        decision = "REUSE_EXISTING_SERVICES"

    elif all(
        state in [
            "REUSE_EXISTING_SERVICE",
            "STARTUP_APPROVAL_REQUIRED"
        ]
        for state in states
    ):

        decision = "STARTUP_APPROVAL_REQUIRED"

    else:

        decision = "MANUAL_REVIEW_REQUIRED"

    return {
        "decision": decision,
        "services": results,
        "planning_only": True,
        "startup_allowed": False,
        "restart_allowed": False,
        "real_generation_enabled": False
    }
