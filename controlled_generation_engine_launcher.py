"""Explicit isolated generation startup. Never restarts an existing engine."""
import os
import sys
import subprocess
import tempfile
import fcntl
from pathlib import Path
from recovered_component_layout import SANDBOX
from recovered_runtime_probe import probe_recovered_runtime
from recovered_external_model_config import configure_external_models
from offline_recovery.snapshot.guarded_source_recovery import verify_source
from controlled_wan22_job import prepare_test_job
from controlled_engine_handoff import prepare_handoff

def launch_generation_engine(layout, prompt, *, approved=False):
    result=dict(status="APPROVAL_REQUIRED",process_spawned=False,submitted=False,
                real_generation_enabled=False)
    if approved is not True:
        return result,None
    fd=None
    try:
        import psutil
        job=prepare_test_job(prompt,approved=True)
        if job.get("status")!="TEST_JOB_PREPARED":
            raise ValueError("JOB_REQUIRED")
        root=SANDBOX.resolve(strict=True)
        source=Path(layout["source"])
        if root!=SANDBOX or layout.get("status")!="LAYOUT_REVIEW_REQUIRED" or layout.get("layout_ready") is not True:
            raise ValueError("LAYOUT_REQUIRED")
        if source.resolve(strict=True)!=source or source.parent.parent!=root or source.name!="ComfyUI":
            raise ValueError("UNSAFE_SOURCE")
        lock_fd=os.open(root/".engine_startup.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        with os.fdopen(lock_fd,"r+") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            def busy():
                return any(c.laddr and c.laddr.port==8188 for c in psutil.net_connections(kind="inet"))
            if busy():
                return dict(result,status="EXISTING_ENGINE_REVIEW_REQUIRED"),None
            if verify_source(source) is False:
                raise ValueError("SOURCE_REVIEW_REQUIRED")
            runtime=probe_recovered_runtime(layout,approved=True)
            if runtime.get("runtime_compatible") is not True or runtime.get("gpu_capacity_preliminary_passed") is not True:
                return dict(result,status="GPU_RUNTIME_REVIEW_REQUIRED"),None
            config=configure_external_models(layout,approved=True)
            if config.get("configuration_created") is not True:
                return dict(result,status="MODEL_CONFIG_REVIEW_REQUIRED"),None
            entry=Path(__file__).resolve().with_name("controlled_generation_engine_entry.py")
            log=Path(tempfile.mkdtemp(prefix="cineforge_generation_",dir=root))/"engine.log"
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1",
                     HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_DATASETS_OFFLINE="1",PIP_NO_INDEX="1")
            env.pop("PYTHONPATH",None)
            if busy():
                return dict(result,status="EXISTING_ENGINE_REVIEW_REQUIRED"),None
            fd,private=prepare_handoff(job["payload"],approved=True)
            with log.open("xb") as stream:
                process=subprocess.Popen([sys.executable,"-B",str(entry),
                    "--approved-single-generation-start",layout["site_packages"],config["configuration"],str(fd)],
                    cwd=str(source),env=env,stdin=subprocess.DEVNULL,stdout=stream,
                    stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(fd,))
            try:
                started=psutil.Process(process.pid).create_time()
            except Exception:
                return dict(result,status="SPAWNED_IDENTITY_REVIEW_REQUIRED",process_spawned=True,
                            pid=process.pid,log=str(log)),None
            return dict(result,status="GENERATION_ENGINE_AWAITING_VERIFICATION",
                        process_spawned=True,pid=process.pid,log=str(log),
                        process_create_time=started,configuration=config["configuration"],
                        handoff_descriptor=fd),private
    except Exception:
        return dict(result,status="GENERATION_STARTUP_REVIEW_REQUIRED"),None
    finally:
        if fd is not None:
            os.close(fd)
