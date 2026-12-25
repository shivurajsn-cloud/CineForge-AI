"""Generation target evidence; does not itself authorize or submit a job."""
from pathlib import Path
import sys
from recovered_engine_identity import verify_engine_identity

def bind_generation_target(layout, launch, *, approved=False):
    if approved is not True:
        raise PermissionError("APPROVAL_REQUIRED")
    if launch.get("status")!="GENERATION_ENGINE_AWAITING_VERIFICATION" or launch.get("process_spawned") is not True:
        raise ValueError("LAUNCH_REQUIRED")
    pid=launch.get("pid")
    if type(pid) is not int or pid<=0:
        raise ValueError("INVALID_PID")
    import psutil
    process=psutil.Process(pid)
    started=process.create_time()
    source=Path(layout["source"]).resolve(strict=True)
    packages=layout["site_packages"]
    entry=Path(__file__).resolve().with_name("controlled_generation_engine_entry.py")
    def matches():
        current=psutil.Process(pid)
        argv=current.cmdline()
        return (current.create_time()==started and current.is_running()
                and Path(current.cwd()).resolve(strict=True)==source
                and len(argv)==7 and Path(argv[0]).resolve()==Path(sys.executable).resolve()
                and argv[1:5]==["-B",str(entry),"--approved-single-generation-start",packages]
                and Path(argv[5]).name=="extra_model_paths.yaml"
                and argv[6].isascii() and argv[6].isdigit() and int(argv[6])>=3)
    if not matches():
        raise ValueError("PROCESS_MISMATCH")
    def verify():
        try:
            if not matches():
                return False
            evidence=verify_engine_identity(layout,approved=True)
            return (evidence.get("status")=="ENGINE_PROCESS_EVIDENCE_ACCEPTED"
                    and evidence.get("process_evidence_passed") is True
                    and evidence.get("pid")==pid and matches())
        except Exception:
            return False
    return verify
