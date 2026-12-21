
from pathlib import Path
import requests
from runtime_detector import find_listener

ROOT = Path("/content/ComfyUI_Stable")
ENV = ROOT / ".cineforge-stable-env-8721754e"
API = ROOT / "cineforge_api/api_0057357bba9e"
STUDIO = ROOT / "cineforge_studio/studio_3fa0506c8ebe"

def verify_services():

    checks = {}

    def check(name, condition):
        checks[name] = bool(condition)

    def get_json(port, endpoint):
        response = requests.get(
            f"http://127.0.0.1:{port}{endpoint}",
            timeout=10
        )
        response.raise_for_status()
        return response.json()

    try:
        engine = find_listener(8188)
        backend = find_listener(8765)
        studio = find_listener(7862)

        check("engine_listener", engine is not None)
        check("backend_listener", backend is not None)
        check("studio_listener", studio is not None)

        if not all([engine, backend, studio]):
            return {
                "decision": "MANUAL_REVIEW_REQUIRED",
                "checks": checks,
                "verified": False
            }

        args = engine.cmdline()

        check(
            "engine_source",
            str(ROOT / "main.py") in args
        )

        check(
            "engine_environment",
            args[0] == str(ENV / "bin/python")
        )

        check(
            "engine_flags",
            all(flag in args for flag in [
                "--lowvram",
                "--fp32-unet",
                "--fp32-vae",
                "--disable-dynamic-vram",
                "--force-upcast-attention"
            ])
        )

        check(
            "backend_directory",
            Path(backend.cwd()).resolve() == API.resolve()
        )

        check(
            "backend_module",
            "guarded_api:app" in backend.cmdline()
        )

        check(
            "studio_directory",
            Path(studio.cwd()).resolve() == STUDIO.resolve()
        )

        check(
            "studio_module",
            "studio_server_v2:app" in studio.cmdline()
        )

        response = requests.get(
            "http://127.0.0.1:7862/",
            timeout=10
        )

        check(
            "studio_html",
            response.status_code == 200
            and response.content ==
            (STUDIO / "studio_mobile_v2.html").read_bytes()
        )

        health = get_json(8765, "/api/health")
        policy = get_json(8765, "/api/policy")

        check("mock_only", health["mode"] == "mock_only")

        check(
            "generation_locked",
            health["generation_enabled"] is False
            and policy["real_generation_enabled"] is False
        )

        check("offline_only", policy["offline_only"] is True)

        check(
            "download_disabled",
            policy["automatic_download_allowed"] is False
        )

        check(
            "install_disabled",
            policy["automatic_install_allowed"] is False
        )

        check(
            "restart_disabled",
            policy["automatic_restart_allowed"] is False
        )

        check(
            "approval_required",
            policy["explicit_approval_required"] is True
        )

        queue = get_json(8188, "/queue")

        check(
            "engine_queue_empty",
            not queue["queue_running"]
            and not queue["queue_pending"]
        )

    except Exception as error:
        return {
            "decision": "MANUAL_REVIEW_REQUIRED",
            "checks": checks,
            "verified": False,
            "error": str(error)
        }

    passed = len(checks) == 19 and all(checks.values())

    return {
        "decision": (
            "REUSE_EXISTING_SERVICES"
            if passed else "MANUAL_REVIEW_REQUIRED"
        ),
        "checks": checks,
        "verified": passed
    }
