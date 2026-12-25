"""Approved local process launch; no restart, installation or generation."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import fcntl
from recovered_component_layout import SANDBOX
from recovered_runtime_probe import probe_recovered_runtime
from recovered_external_model_config import configure_external_models
from offline_recovery.snapshot.guarded_source_recovery import verify_source

def launch_guarded_engine(layout, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", process_spawned=False,
                  services_started=False, identity_verified=False,
                  connection_applied=False, real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        import psutil
        root = SANDBOX.resolve(strict=True)
        if root != SANDBOX or layout.get("status") != "LAYOUT_REVIEW_REQUIRED" or layout.get("layout_ready") is not True:
            raise ValueError("LAYOUT_REQUIRED")
        source = Path(layout["source"])
        if source.resolve(strict=True) != source or source.parent.parent != root or source.name != "ComfyUI":
            raise ValueError("UNSAFE_SOURCE")
        lock_path = root / ".engine_startup.lock"
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "r+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            def port_busy():
                return any(c.laddr and c.laddr.port == 8188 for c in psutil.net_connections(kind="inet"))
            if port_busy():
                return dict(result, status="EXISTING_ENGINE_REVIEW_REQUIRED")
            if verify_source(source) is False:
                raise ValueError("SOURCE_REVIEW_REQUIRED")
            runtime = probe_recovered_runtime(layout, approved=True)
            if runtime.get("runtime_compatible") is not True or runtime.get("gpu_capacity_preliminary_passed") is not True:
                return dict(result, status="GPU_RUNTIME_REVIEW_REQUIRED")
            config = configure_external_models(layout, approved=True)
            if config.get("configuration_created") is not True:
                return dict(result, status="MODEL_CONFIG_REVIEW_REQUIRED")
            entry = Path(__file__).resolve().with_name("recovered_guarded_engine_entry.py")
            workspace = Path(tempfile.mkdtemp(prefix="cineforge_engine_", dir=root))
            log = workspace / "engine.log"
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                       HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                       HF_DATASETS_OFFLINE="1", PIP_NO_INDEX="1")
            env.pop("PYTHONPATH", None)
            if port_busy():
                return dict(result, status="EXISTING_ENGINE_REVIEW_REQUIRED")
            with log.open("xb") as stream:
                process = subprocess.Popen([sys.executable, "-B", str(entry),
                    "--approved-isolated-start", layout["site_packages"], config["configuration"]],
                    cwd=str(source), env=env, stdin=subprocess.DEVNULL,
                    stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            return dict(result, status="ENGINE_SPAWNED_AWAITING_VERIFICATION",
                        process_spawned=True, pid=process.pid, log=str(log))
    except Exception:
        return dict(result, status="ENGINE_STARTUP_REVIEW_REQUIRED")
