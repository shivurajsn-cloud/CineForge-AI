"""Read-only Linux engine identity checks; not a connection authorization."""
from pathlib import Path
from offline_recovery.snapshot.guarded_source_recovery import verify_source
from recovered_component_layout import SANDBOX
from recovered_engine_discovery import discover_engine

def verify_engine_identity(layout, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", identity_verified=False,
                  connection_applied=False, services_started=False,
                  real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        import psutil
        if layout.get("status") != "LAYOUT_REVIEW_REQUIRED" or layout.get("layout_ready") is not True:
            raise ValueError("LAYOUT_REQUIRED")
        source = Path(layout["source"])
        if source.resolve(strict=True) != source or source.parent.parent != SANDBOX or source.name != "ComfyUI":
            raise ValueError("UNSAFE_SOURCE")
        def listener():
            entries = [c for c in psutil.net_connections(kind="inet")
                       if c.status == psutil.CONN_LISTEN and c.laddr.port == 8188]
            if len(entries) != 1 or entries[0].laddr.ip != "127.0.0.1" or not entries[0].pid:
                raise ValueError("LISTENER_REVIEW_REQUIRED")
            return entries[0].pid
        pid = listener()
        process = psutil.Process(pid)
        started = process.create_time()
        if Path(process.cwd()).resolve(strict=True) != source:
            raise ValueError("SOURCE_MISMATCH")
        # Source verification raises on a mismatch; do not infer trust from HTTP.
        verified = verify_source(source)
        if verified is False:
            raise ValueError("SOURCE_VERIFICATION_FAILED")
        nodes = discover_engine(approved=True)
        if nodes.get("nodes_ready") is not True:
            raise ValueError("NODE_REVIEW_REQUIRED")
        if listener() != pid or psutil.Process(pid).create_time() != started:
            raise ValueError("PROCESS_CHANGED")
        return dict(result, status="ENGINE_PROCESS_EVIDENCE_ACCEPTED",
                    process_evidence_passed=True, pid=pid, source=str(source))
    except Exception:
        return dict(result, status="ENGINE_IDENTITY_REVIEW_REQUIRED")
