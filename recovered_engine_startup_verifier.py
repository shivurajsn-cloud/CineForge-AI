"""Bounded read-only verification of a newly spawned guarded engine."""
import time
from pathlib import Path
from recovered_engine_identity import verify_engine_identity

def verify_started_engine(layout, launch, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", startup_verified=False,
                  identity_verified=False, connection_applied=False,
                  real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        import psutil
        if launch.get("status") != "ENGINE_SPAWNED_AWAITING_VERIFICATION" or launch.get("process_spawned") is not True:
            raise ValueError("LAUNCH_REQUIRED")
        pid = launch["pid"]
        if type(pid) is not int or pid <= 0:
            raise ValueError("INVALID_PID")
        process = psutil.Process(pid)
        started = process.create_time()
        entry = Path(__file__).resolve().with_name("recovered_guarded_engine_entry.py")
        def check_process():
            current = psutil.Process(pid)
            argv = current.cmdline()
            return (current.create_time() == started and current.is_running()
                    and len(argv) == 6 and argv[1:4] == ["-B", str(entry), "--approved-isolated-start"]
                    and argv[4] == layout["site_packages"]
                    and Path(current.cwd()).resolve(strict=True) == Path(layout["source"]))
        for attempt in range(30):
            if not check_process():
                raise ValueError("PROCESS_MISMATCH")
            evidence = verify_engine_identity(layout, approved=True)
            if (evidence.get("status") == "ENGINE_PROCESS_EVIDENCE_ACCEPTED"
                    and evidence.get("process_evidence_passed") is True
                    and evidence.get("pid") == pid and check_process()):
                return dict(result, status="GUARDED_ENGINE_READINESS_EVIDENCE_ACCEPTED",
                            startup_verified=True, pid=pid)
            if attempt < 29:
                time.sleep(2)
        return dict(result, status="ENGINE_STARTUP_TIMEOUT")
    except Exception:
        return dict(result, status="ENGINE_STARTUP_VERIFICATION_REQUIRED")
