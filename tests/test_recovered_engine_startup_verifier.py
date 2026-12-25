import sys
from pathlib import Path
from types import SimpleNamespace as NS
import pytest
import recovered_engine_startup_verifier as verifier

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    assert verifier.verify_started_engine(None, None, approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "pid", "command", "cwd", "dead", "timeout", "other_pid"])
def test_verification(monkeypatch, tmp_path, fault):
    entry = Path(verifier.__file__).resolve().with_name("recovered_guarded_engine_entry.py")
    argv = [sys.executable, "-B", str(entry), "--approved-isolated-start", "/mock/site-packages", "/mock/config.yaml"]
    if fault=="command":
        argv[3] = "--unexpected"
    monkeypatch.setitem(sys.modules, "psutil", NS(Process=lambda pid: NS(
        create_time=lambda: 123, is_running=lambda: fault!="dead",
        cmdline=lambda: argv, cwd=lambda: str(tmp_path.parent if fault=="cwd" else tmp_path))))
    calls = []
    def evidence(*args, **kwargs):
        calls.append(1)
        return dict(status="ENGINE_PROCESS_EVIDENCE_ACCEPTED", process_evidence_passed=fault!="timeout",
                    pid=43 if fault=="other_pid" else 42)
    monkeypatch.setattr(verifier, "verify_engine_identity", evidence)
    monkeypatch.setattr(verifier.time, "sleep", lambda seconds: None)
    result = verifier.verify_started_engine(dict(source=str(tmp_path), site_packages="/mock/site-packages"),
        dict(status="ENGINE_SPAWNED_AWAITING_VERIFICATION", process_spawned=True,
             pid=True if fault=="pid" else 42), approved=True)
    assert result["startup_verified"] is (fault is None)
    for key in ("identity_verified", "connection_applied", "real_generation_enabled"):
        assert result[key] is False
    if fault in ("timeout", "other_pid"):
        assert len(calls)==30
        assert result["status"]=="ENGINE_STARTUP_TIMEOUT"
    elif fault is None:
        assert len(calls)==1
    else:
        assert not calls
        assert result["status"]=="ENGINE_STARTUP_VERIFICATION_REQUIRED"
