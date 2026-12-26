"""Explicit CPU Studio reuse; GPU generation remains separately approved."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
from studio_recovery_launcher import process_listeners, NoRedirect

PORT = 7866
REVISION = "70291fcd0d964657bf59b16b151c9ac94af2a7aa"
COMMAND = """
from studio_recovery_launcher import guard
from app import app
import uvicorn

uvicorn.run(
    guard(app),
    host="127.0.0.1",
    port=7866,
    workers=1,
    proxy_headers=False
)
"""

def reuse_cpu_studio(pid, source, *, approved=False):
    report = dict(status="APPROVAL_REQUIRED", preview_ready=False,
                  engine_started=False, generation_started=False,
                  process_started=False)
    if approved is not True:
        return report
    try:
        import psutil
        if type(pid) is not int or pid <= 0:
            raise ValueError("Invalid PID")
        root = Path(source)
        if not root.is_absolute() or root.resolve(strict=True) != root:
            raise ValueError("Invalid source")
        p = psutil.Process(pid)
        created = p.create_time()
        def identity():
            listeners = [c for c in process_listeners(p)
                         if c.status == "LISTEN"]
            return (p.is_running() and p.create_time() == created
                    and p.cwd() == str(root)
                    and Path(p.exe()).resolve() == Path(sys.executable).resolve()
                    and p.cmdline()[1:] == ["-B", "-c", COMMAND]
                    and len(listeners) == 1
                    and listeners[0].laddr.ip == "127.0.0.1"
                    and listeners[0].laddr.port == PORT)
        if not identity():
            raise ValueError("Listener identity")
        def git(*args):
            return subprocess.check_output(["git", "-C", str(root), *args],
                                           text=True, timeout=30).strip()
        if git("rev-parse", "HEAD") != REVISION or git("status", "--porcelain"):
            raise ValueError("Source revision")
        env = p.environ()
        if any(env.get(k) != v for k,v in {
            "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "CINEFORGE_REFERENCE_UPLOAD_ENABLED": "0",
            "COMFYUI_URL": "http://127.0.0.1:8188"
        }.items()):
            raise ValueError("Environment")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        def get(path):
            with opener.open(f"http://127.0.0.1:{PORT}" + path, timeout=10) as response:
                raw = response.read(1048577)
                if response.status != 200 or len(raw) > 1048576:
                    raise ValueError("HTTP response")
                return raw
        backend = json.loads(get("/api/backend/status"))
        state = json.loads(get("/api/runtime/recovery-state"))
        locks = ("real_generation_enabled", "recovery_executed", "connection_applied",
                 "services_started", "automatic_startup_enabled", "automatic_restart_allowed",
                 "automatic_install_allowed", "automatic_download_allowed", "overwrite_allowed")
        for data in (backend, state):
            if (data.get("read_only") is not True or data.get("mock_only") is not True
                    or any(data.get(k) is not False for k in locks)):
                raise ValueError("Safety locks")
        if any(state.get(k) is not False for k in ("app_ready", "identity_verified", "recovery_allowed", "execution_ready")):
            raise ValueError("Recovery safety locks")
        if state.get("status") != "CPU_PREVIEW_ONLY" or state.get("next_action") != "KEEP_EXISTING_PREVIEW":
            raise ValueError("CPU state")
        if b"Recovery status" not in get("/studio") or not identity():
            raise ValueError("Preview identity")
        return dict(report, status="CPU_PREVIEW_REUSED", preview_ready=True,
                    pid=pid, url=f"http://127.0.0.1:{PORT}/studio")
    except Exception as exc:
        return dict(report, status="CPU_PREVIEW_REVIEW_REQUIRED", error=type(exc).__name__)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("cpu", "gpu"), required=True)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--source")
    parser.add_argument("--approve-preview", action="store_true")
    parser.add_argument("--prompt")
    parser.add_argument("--approve-offline-generation", action="store_true")
    args = parser.parse_args()
    if args.mode == "cpu":
        report = reuse_cpu_studio(args.pid, args.source, approved=args.approve_preview)
        print(json.dumps(report))
        return 0 if report["preview_ready"] else 1
    if not args.approve_offline_generation or not args.prompt:
        print(json.dumps(dict(status="GENERATION_APPROVAL_REQUIRED")))
        return 1
    from offline_video_launcher import prepare_application, port_available, PORT as video_port
    report, app = prepare_application(args.prompt, approved=True)
    print(json.dumps(report), flush=True)
    if app is None or not port_available():
        return 1
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=video_port, workers=1, proxy_headers=False)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
