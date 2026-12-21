
from pathlib import Path
import subprocess
import requests
import psutil
import socket
import hashlib
import time
import uuid
import sys

SANDBOX_ROOT = Path(
    "/content/cineforge_recovery_tests"
)

TRUSTED_SCRIPT = SANDBOX_ROOT / (
    "service_test_f8ff13f0c1a7/test_service.py"
)

PORT = 8799

def listeners(port):

    return [
        item
        for item in psutil.net_connections(kind="inet")
        if item.status == psutil.CONN_LISTEN
        and item.laddr.port == port
    ]

def run_sandbox_startup(
    expected_sha256,
    approved=False
):

    if approved is not True:

        return {
            "status": "APPROVAL_REQUIRED",
            "started": False
        }

    if (
        not TRUSTED_SCRIPT.is_file()
        or TRUSTED_SCRIPT.is_symlink()
        or not TRUSTED_SCRIPT.resolve().is_relative_to(
            SANDBOX_ROOT.resolve()
        )
    ):

        return {
            "status": "UNSAFE_SOURCE",
            "started": False
        }

    data = TRUSTED_SCRIPT.read_bytes()

    if hashlib.sha256(data).hexdigest() != expected_sha256:

        return {
            "status": "CHECKSUM_MISMATCH",
            "started": False
        }

    if listeners(PORT):

        return {
            "status": "PORT_CONFLICT",
            "started": False
        }

    try:

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", PORT))

    except OSError:

        return {
            "status": "PORT_CONFLICT",
            "started": False
        }

    folder = SANDBOX_ROOT / (
        "executor_" + uuid.uuid4().hex[:12]
    )

    folder.mkdir(exist_ok=False)

    script = folder / "test_service.py"

    with script.open("xb") as f:
        f.write(data)

    command = [
        sys.executable,
        "-B",
        str(script)
    ]

    process = None
    verified = False
    stopped = False

    try:

        with (folder / "service.log").open("xb") as log:

            process = subprocess.Popen(
                command,
                cwd=str(folder),
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True
            )

        for attempt in range(30):

            if process.poll() is not None:
                break

            try:

                response = requests.get(
                    "http://127.0.0.1:8799/health",
                    timeout=1
                )

                health = response.json()
                active = listeners(PORT)

                verified = (
                    response.status_code == 200
                    and len(active) == 1
                    and active[0].pid == process.pid
                    and active[0].laddr.ip == "127.0.0.1"
                    and psutil.Process(
                        process.pid
                    ).cmdline() == command
                    and health.get("service")
                    == "cineforge_sandbox"
                    and health.get("status") == "online"
                    and health.get("mock_only") is True
                    and health.get(
                        "generation_enabled"
                    ) is False
                )

                if verified:
                    break

            except (
                requests.RequestException,
                ValueError,
                psutil.Error
            ):
                pass

            time.sleep(0.5)

    finally:

        if process is not None:

            if process.poll() is None:

                process.terminate()

                try:
                    process.wait(timeout=10)

                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)

            stopped = process.poll() is not None

    released = not listeners(PORT)

    return {
        "status": (
            "SANDBOX_STARTUP_VERIFIED"
            if verified and stopped and released
            else "SANDBOX_STARTUP_FAILED"
        ),
        "started": process is not None,
        "health_verified": verified,
        "stopped": stopped,
        "port_released": released,
        "sandbox_only": True,
        "production_launch_allowed": False,
        "real_generation_enabled": False,
        "sandbox_path": str(folder)
    }
