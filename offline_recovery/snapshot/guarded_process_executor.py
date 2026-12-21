
from pathlib import Path
import hashlib
import json
import os
import socket
import subprocess
import time
import uuid
import fcntl
import psutil
import requests

ROOT = Path(__file__).parent
ENGINE = Path("/content/ComfyUI_Stable")
DRIVE = Path("/content/drive/MyDrive/CineForge-AI")

ORDER = ("comfyui", "backend", "studio")

CONTROLLER_SHA = (
    "d0cc219cb8e74d3146a713a452ace9742"
    "1c17b61db80e303f7dcd196bae2f1ce"
)

CONFIG_SHA = (
    "74bf47546e6ce938998c1d81376fac989"
    "6177510b3cc951ac7f47789bec6093a"
)

LAUNCHER_SHA = (
    "ae78ea567f91e61f0e0f2643fa6ec5a0b"
    "003b4684d32fe152c961e197cb344ff"
)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_app_files():

    groups = [
        (
            "cineforge_backend/20261219_135901_2e12dc74",
            "Backend/20261219_135901_2e12dc74",
            "manifest.json", 9
        ),
        (
            "cineforge_api/api_0057357bba9e",
            "API/api_0057357bba9e",
            "api_manifest.json", 7
        ),
        (
            "cineforge_studio/studio_3fa0506c8ebe",
            "Studio/studio_3fa0506c8ebe",
            "studio_manifest.json", 12
        )
    ]

    for local, backup, manifest, count in groups:

        local = ENGINE / local
        backup = DRIVE / backup

        data = (local / manifest).read_bytes()

        if data != (backup / manifest).read_bytes():
            return False

        entries = json.loads(data)

        if len(entries) != count:
            return False

        for entry in entries:

            name = entry["file"]

            if Path(name).name != name:
                return False

            a = local / name
            b = backup / name

            if (
                not a.is_file()
                or not b.is_file()
                or a.is_symlink()
                or b.is_symlink()
                or a.stat().st_size != entry["size_bytes"]
                or sha(a) != entry["sha256"]
                or sha(b) != entry["sha256"]
            ):
                return False

    return True

def verify_source():

    revision = subprocess.check_output(
        ["git", "-C", str(ENGINE), "rev-parse", "HEAD"],
        text=True
    ).strip()

    changes = subprocess.check_output(
        ["git", "-C", str(ENGINE),
         "diff", "HEAD", "--name-only"],
        text=True
    ).splitlines()

    return (
        revision ==
        "3345662d7ab15b79fad722a618152b8d3d4dc7a7"
        and not changes
    )

def verify_backend_policy():

    health = requests.get(
        "http://127.0.0.1:8765/api/health",
        timeout=5
    )

    policy = requests.get(
        "http://127.0.0.1:8765/api/policy",
        timeout=5
    )

    health.raise_for_status()
    policy.raise_for_status()

    h = health.json()
    p = policy.json()

    return (
        h.get("mode") == "mock_only"
        and h.get("generation_enabled") is False
        and p.get("mock_only") is True
        and p.get("offline_only") is True
        and p.get("explicit_approval_required") is True
        and all(
            p.get(key) is False
            for key in [
                "real_generation_enabled",
                "automatic_restart_allowed",
                "automatic_download_allowed",
                "automatic_install_allowed"
            ]
        )
    )

def verify_owned_listener(service, pid):

    listeners = [
        item
        for item in psutil.net_connections(kind="inet")
        if item.status == psutil.CONN_LISTEN
        and item.laddr.port == service["port"]
    ]

    return (
        len(listeners) == 1
        and listeners[0].pid == pid
        and listeners[0].laddr.ip == "127.0.0.1"
    )

def execute_startup(approved=False):

    result = {
        "status": "STARTUP_BLOCKED",
        "started": [],
        "reused": [],
        "logs": [],
        "app_ready": False,
        "real_generation_enabled": False,
        "restart_allowed": False
    }

    if approved is not True:
        result["status"] = "APPROVAL_REQUIRED"
        return result

    try:

        for name, expected in [
            ("offline_startup_controller.py", CONTROLLER_SHA),
            ("one_click_launcher.py", LAUNCHER_SHA),
            ("service_config.json", CONFIG_SHA)
        ]:

            if sha(ROOT / name) != expected:
                raise RuntimeError(
                    "Integrity failure: " + name
                )

        import offline_startup_controller as controller
        import one_click_launcher as launcher

        if not launcher.verify_integrity():
            raise RuntimeError("Startup manifest invalid")

        from service_startup_planner import plan_service

        if not verify_app_files():
            raise RuntimeError("Application integrity failure")

        if not verify_source():
            raise RuntimeError("Source verification failure")

        # Prevent simultaneous cooperating launchers.
        lock_path = Path("/tmp/cineforge_startup.lock")

        fd = os.open(
            lock_path,
            os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
            0o600
        )

        with os.fdopen(fd, "r+") as lock:

            fcntl.flock(
                lock,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )

            prepared = controller.prepare_offline_startup(
                approved=True
            )

            if prepared["status"] not in [
                "ALL_SERVICES_REUSED",
                "MISSING_SERVICES_PREPARED"
            ]:

                result["status"] = prepared["status"]
                return result

            config = json.loads(
                (ROOT / "service_config.json").read_text()
            )

            for name in ORDER:

                service = config["services"][name]

                # Verify earlier dependencies.
                for dependency in ORDER[:ORDER.index(name)]:

                    if plan_service(
                        config["services"][dependency]
                    ) != "REUSE_EXISTING_SERVICE":

                        raise RuntimeError(
                            "Dependency not ready: " + dependency
                        )

                if name == "studio":

                    if not verify_backend_policy():
                        raise RuntimeError("Unsafe backend policy")

                state = plan_service(service)

                if state == "REUSE_EXISTING_SERVICE":

                    if name == "backend":
                        if not verify_backend_policy():
                            raise RuntimeError("Unsafe backend policy")

                    result["reused"].append(name)
                    continue

                if (
                    state != "STARTUP_APPROVAL_REQUIRED"
                    or name not in prepared["missing_services"]
                ):

                    raise RuntimeError(
                        "Unsafe service state: " + name
                    )

                with socket.socket() as sock:
                    sock.bind(
                        ("127.0.0.1", service["port"])
                    )

                log = Path(service["cwd"]) / (
                    "startup_" + uuid.uuid4().hex + ".log"
                )

                env = os.environ.copy()

                env.update({
                    "HF_HUB_OFFLINE": "1",
                    "TRANSFORMERS_OFFLINE": "1",
                    "PYTHONDONTWRITEBYTECODE": "1"
                })

                with log.open("xb") as output:

                    process = subprocess.Popen(
                        service["command"],
                        cwd=service["cwd"],
                        env=env,
                        stdout=output,
                        stderr=subprocess.STDOUT,
                        start_new_session=True
                    )

                result["started"].append({
                    "service": name,
                    "pid": process.pid
                })

                result["logs"].append(str(log))

                deadline = time.monotonic() + 180
                ready = False

                while time.monotonic() < deadline:

                    if process.poll() is not None:
                        break

                    if (
                        verify_owned_listener(
                            service, process.pid
                        )
                        and plan_service(service)
                        == "REUSE_EXISTING_SERVICE"
                    ):
                        ready = True
                        break

                    time.sleep(2)

                if not ready:

                    raise RuntimeError(
                        "Startup health failure: " + name
                    )

                if name == "backend":

                    if not verify_backend_policy():
                        raise RuntimeError("Unsafe backend policy")

            final = launcher.launch_app()

            result["app_ready"] = (
                final.get("app_ready") is True
            )

            result["status"] = (
                "APP_READY"
                if result["app_ready"]
                else "FINAL_VERIFICATION_FAILED"
            )

            result["studio_port"] = (
                7862 if result["app_ready"] else None
            )

            return result

    except Exception as error:

        result["status"] = "STARTUP_REVIEW_REQUIRED"
        result["error"] = str(error)

        return result
