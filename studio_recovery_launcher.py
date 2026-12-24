"""Explicitly approved, local read-only Studio recovery. No engine recovery."""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

REPO = "https://github.com/shivurajsn-cloud/CineForge-AI.git"
REVISION = "ee2b057bb199ab8a7153f867f454dc1b5c47ee10"
PORT = 7864
PACKAGES = ("fastapi", "uvicorn", "httpx", "pydantic", "psutil", "PIL")
ALLOWED = ("/studio", "/api/health", "/api/backend/status", "/api/runtime/status", "/api/runtime/recovery-state",
           "/api/gpu/fallback", "/api/credits/status", "/api/credits/expiry",
           "/api/spending-policy", "/api/image-to-video/candidates",
           "/api/image-to-video/wan22/readiness", "/api/image-to-video/wan22/weights")

def guard(app):
    from starlette.responses import JSONResponse
    async def wrapped(scope, receive, send):
        if scope["type"] == "http":
            if scope["method"] != "GET":
                return await JSONResponse({"status": "PREVIEW_WRITE_LOCKED"}, status_code=405)(scope, receive, send)
            if scope["path"] not in ALLOWED:
                return await JSONResponse({"status": "PREVIEW_ROUTE_LOCKED"}, status_code=403)(scope, receive, send)
        elif scope["type"] == "websocket":
            return await send({"type": "websocket.close", "code": 1008})
        await app(scope, receive, send)
    return wrapped

def port_free():
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", PORT))
            return True
        except OSError:
            return False

def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True,
                                   stderr=subprocess.STDOUT, timeout=180).strip()

def verify_source(root):
    return (git(root, "rev-parse", "HEAD") == REVISION
            and git(root, "status", "--porcelain") == ""
            and all((root / name).is_file() and not (root / name).is_symlink()
                    for name in ("app.py", "studio.html", "backend_status_api.py",
                                 "runtime_status_api.py", "runtime_compatibility_manager.py",
                                 "automatic_recovery_state_manager.py", "backend_connection_manager.py")))

def process_listeners(process):
    method = getattr(process, "net_connections", None)
    if not callable(method):
        method = getattr(process, "connections", None)
    if not callable(method):
        raise RuntimeError("PROCESS_CONNECTION_API_UNAVAILABLE")
    return method(kind="tcp")

def owns_listener(process):
    return any(c.status == "LISTEN" and c.laddr.ip == "127.0.0.1"
               and c.laddr.port == PORT for c in process_listeners(process))

def inspect_existing():
    """Report listener identity evidence only; never trust or reuse unknown services."""
    import psutil
    evidence = []
    for process in psutil.process_iter():
        try:
            if owns_listener(process):
                evidence.append(dict(pid=process.pid, cwd=process.cwd(),
                                     executable=process.exe(),
                                     created=process.create_time()))
        except (psutil.Error, OSError, RuntimeError):
            continue
    return evidence

def launch_code(directory):
    return ("import sys; sys.path.insert(0, " + repr(str(directory)) +
            "); from studio_recovery_launcher import guard; sys.path.pop(0); "
            "from app import app; import uvicorn; "
            "uvicorn.run(guard(app), host='127.0.0.1', port=7864)")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def verify_preview_http():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    base = "http://127.0.0.1:7864"
    with opener.open(base + "/api/backend/status", timeout=5) as response:
        data = json.loads(response.read(1048577))
    false_flags = ("real_generation_enabled", "recovery_executed", "connection_applied",
                   "services_started", "automatic_startup_enabled", "automatic_restart_allowed",
                   "automatic_install_allowed", "automatic_download_allowed", "overwrite_allowed")
    if not (isinstance(data, dict) and data.get("read_only") is True
            and data.get("mock_only") is True
            and all(data.get(k) is False for k in false_flags)):
        return False
    with opener.open(base + "/api/runtime/recovery-state", timeout=10) as response:
        raw = response.read(1048577)
        if response.status != 200 or len(raw) > 1048576:
            return False
        state = json.loads(raw)
    actions = {"CPU_PREVIEW_ONLY": "KEEP_EXISTING_PREVIEW",
               "GPU_RECOVERY_REQUIRED": "VERIFY_OFFLINE_RECOVERY_PLAN",
               "ENGINE_IDENTITY_REVIEW": "VERIFY_EXISTING_ENGINE",
               "MANUAL_REVIEW_REQUIRED": "REVIEW_EVIDENCE"}
    if not (isinstance(state, dict) and state.get("read_only") is True
            and state.get("mock_only") is True
            and state.get("status") in actions
            and state.get("next_action") == actions[state["status"]]
            and all(state.get(k) is False for k in false_flags + (
                "app_ready", "identity_verified", "recovery_allowed", "execution_ready"))):
        return False
    with opener.open(base + "/studio", timeout=5) as response:
        return response.status == 200 and b"Recovery status" in response.read(1048576)

def git_blob_hash(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + bytes(1) + raw).hexdigest()

def verify_existing(evidence):
    """Conservative local verification, not cryptographic attestation of process memory."""
    import psutil
    if len(evidence) != 1:
        return None
    item = evidence[0]
    process = psutil.Process(item["pid"])
    created = process.create_time()
    root = Path(process.cwd())
    args = process.cmdline()
    if (created != item["created"] or len(args) != 4 or args[1:3] != ["-B", "-c"]
            or Path(process.exe()).resolve() != Path(sys.executable).resolve()
            or Path(args[0]).resolve() != Path(sys.executable).resolve()
            or not owns_listener(process) or not verify_source(root)):
        return None
    # Parse only the literal launcher directory, then compare the entire command.
    tree = ast.parse(args[3])
    call = tree.body[1].value
    directory = Path(ast.literal_eval(call.args[1]))
    if not directory.is_absolute() or args[3] != launch_code(directory):
        return None
    module = directory / "studio_recovery_launcher.py"
    if not module.is_file() or module.is_symlink():
        return None
    raw = module.read_bytes()
    blob = git_blob_hash(raw)
    # Previously reviewed launcher blobs, or this exact launcher version.
    if raw != Path(__file__).read_bytes():
        return None
    env = process.environ()
    expected = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                "PYTHONDONTWRITEBYTECODE": "1", "COMFYUI_URL": "http://127.0.0.1:8188",
                "CINEFORGE_REFERENCE_UPLOAD_ENABLED": "0"}
    if any(env.get(k) != v for k, v in expected.items()):
        return None
    if not verify_preview_http():
        return None
    if (process.create_time() != created or not process.is_running()
            or process.cmdline() != args or process.cwd() != str(root)
            or not owns_listener(process)):
        return None
    return dict(pid=process.pid, source=str(root), port=PORT, path="/studio",
                status="PREVIEW_READY", preview_ready=True, service_reused=True)

def existing_result(result):
    evidence = inspect_existing()
    try:
        verified = verify_existing(evidence)
    except Exception:
        verified = None
    if verified is not None:
        return dict(result, **verified)
    return dict(result, status="PORT_OCCUPIED_REVIEW_REQUIRED", listeners=evidence)

def recover(approved=False, source=None):
    result = dict(status="APPROVAL_REQUIRED", preview_ready=False,
                  real_generation_enabled=False, engine_started=False,
                  automatic_install_allowed=False, automatic_download_allowed=False,
                  overwrite_allowed=False, restart_allowed=False)
    if approved is not True:
        return result
    try:
        missing = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
        if missing:
            return dict(result, status="DEPENDENCIES_MISSING", missing=missing)
        if not port_free():
            return existing_result(result)
        if source is None:
            root = Path(tempfile.mkdtemp(prefix="cineforge_one_click_"))
            git(root, "clone", "--no-checkout", REPO, ".")
            git(root, "checkout", "--detach", REVISION)
        else:
            root = Path(source).resolve(strict=True)
        if not verify_source(root):
            return dict(result, status="SOURCE_VERIFICATION_FAILED")
        if not port_free():
            return existing_result(result)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HF_HUB_OFFLINE="1",
                   TRANSFORMERS_OFFLINE="1", COMFYUI_URL="http://127.0.0.1:8188",
                   CINEFORGE_REFERENCE_UPLOAD_ENABLED="0")
        # Import the trusted launcher from its own directory, then the pinned app.
        code = launch_code(Path(__file__).resolve().parent)
        with tempfile.NamedTemporaryFile(prefix="cineforge_studio_", suffix=".log", delete=False) as log:
            proc = subprocess.Popen([sys.executable, "-B", "-c", code], cwd=root,
                                    env=env, stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=True)
            result.update(pid=proc.pid, log=log.name, source=str(root))
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        import psutil
        for _ in range(30):
            if proc.poll() is not None:
                break
            try:
                process = psutil.Process(proc.pid)
                if (process.cwd() != str(root) or process.cmdline() != [sys.executable, "-B", "-c", code]
                        or not owns_listener(process)):
                    time.sleep(1)
                    continue
                with opener.open("http://127.0.0.1:7864/api/backend/status", timeout=5) as response:
                    data = json.loads(response.read(1048576))
                if (isinstance(data, dict) and data.get("read_only") is True
                        and data.get("mock_only") is True
                        and data.get("real_generation_enabled") is False
                        and verify_preview_http()):
                    return dict(result, status="PREVIEW_READY", preview_ready=True, port=PORT, path="/studio")
            except (OSError, ValueError, psutil.Error):
                pass
            time.sleep(1)
        return dict(result, status="STARTUP_REVIEW_REQUIRED")
    except Exception as exc:
        return dict(result, status="RECOVERY_REVIEW_REQUIRED", error=type(exc).__name__ + ": " + str(exc))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--approve-preview", action="store_true")
    parser.add_argument("--source")
    args = parser.parse_args()
    result = recover(args.approve_preview, args.source)
    print(json.dumps(result))
    sys.exit(0 if result["preview_ready"] else 1)
