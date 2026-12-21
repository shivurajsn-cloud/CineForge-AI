
from pathlib import Path
import sys
import socket
import shutil
import psutil
import requests
import torch

ROOT = Path("/content/ComfyUI_Stable")
DRIVE = Path("/content/drive/MyDrive/CineForge-AI")
RECOVERY = DRIVE / "Recovery/20261220_100130_15d1c9b7"
ENV = ROOT / ".cineforge-stable-env-8721754e"


def detect_service(port, endpoint):

    url = f"http://127.0.0.1:{port}{endpoint}"

    try:
        response = requests.get(url, timeout=5)

        if response.status_code == 200:
            return "HTTP_RESPONDING"

        return "RESPONDING_UNHEALTHY"

    except requests.RequestException:

        with socket.socket() as sock:
            sock.settimeout(2)

            occupied = sock.connect_ex(
                ("127.0.0.1", port)
            ) == 0

        return "PORT_OCCUPIED" if occupied else "OFFLINE"


def detect_runtime():

    gpu_available = torch.cuda.is_available()

    result = {
        "python": sys.version.split()[0],
        "colab_detected": "google.colab" in sys.modules,
        "gpu_available": gpu_available,
        "gpu_name": (
            torch.cuda.get_device_name(0)
            if gpu_available else None
        ),
        "ram_gib": round(
            psutil.virtual_memory().total / 1024**3, 2
        ),
        "free_disk_gib": round(
            shutil.disk_usage("/content").free / 1024**3, 2
        ),
        "drive_available": DRIVE.is_dir(),
        "recovery_available": (
            RECOVERY / "recovery_manifest.json"
        ).is_file(),
        "source_available": (ROOT / "main.py").is_file(),
        "environment_available": (
            ENV / "bin/python"
        ).is_file(),
        "services": {
            "comfyui": detect_service(
                8188, "/system_stats"
            ),
            "backend": detect_service(
                8765, "/api/health"
            ),
            "studio": detect_service(
                7862, "/"
            )
        }
    }

    return result


def find_listener(port):

    matches = {
        conn.pid
        for conn in psutil.net_connections(kind="inet")
        if conn.status == psutil.CONN_LISTEN
        and conn.laddr.port == port
        and conn.laddr.ip == "127.0.0.1"
        and conn.pid is not None
    }

    if len(matches) != 1:
        return None

    return psutil.Process(matches.pop())



def startup_decision(runtime):

    if not runtime["drive_available"]:
        return "DRIVE_CONNECTION_REQUIRED"

    if not runtime["recovery_available"]:
        return "RECOVERY_BACKUP_REQUIRED"

    if not runtime["gpu_available"]:
        return "GPU_REQUIRED"

    if not runtime["source_available"]:
        return "SOURCE_RECOVERY_REQUIRED"

    if not runtime["environment_available"]:
        return "ENVIRONMENT_RECOVERY_REQUIRED"

    states = list(runtime["services"].values())

    if any(
        state in [
            "PORT_OCCUPIED",
            "RESPONDING_UNHEALTHY"
        ]
        for state in states
    ):
        return "MANUAL_SERVICE_REVIEW_REQUIRED"

    if all(
        state == "HTTP_RESPONDING"
        for state in states
    ):
        return "SERVICE_IDENTITY_VERIFICATION_REQUIRED"

    return "STARTUP_PREFLIGHT_REQUIRED"
