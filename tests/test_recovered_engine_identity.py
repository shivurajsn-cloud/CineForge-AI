import sys
from types import SimpleNamespace as NS
import pytest
import recovered_engine_identity as identity

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    assert identity.verify_engine_identity(None, approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "public", "missing", "duplicate", "cwd", "revision", "nodes", "changed"])
def test_identity(monkeypatch, tmp_path, fault):
    root = tmp_path / "sandbox"
    source = root / "workspace" / "ComfyUI"
    source.mkdir(parents=True)
    monkeypatch.setattr(identity, "SANDBOX", root)
    calls = []
    def listeners(**kwargs):
        calls.append(1)
        entry = NS(status="LISTEN", laddr=NS(port=8188, ip="0.0.0.0" if fault=="public" else "127.0.0.1"),
                   pid=43 if fault=="changed" and len(calls)>1 else 42)
        return [] if fault=="missing" else [entry, entry] if fault=="duplicate" else [entry]
    monkeypatch.setitem(sys.modules, "psutil", NS(CONN_LISTEN="LISTEN", net_connections=listeners,
        Process=lambda pid: NS(create_time=lambda: 123, cwd=lambda: str(tmp_path if fault=="cwd" else source))))
    monkeypatch.setattr(identity, "verify_source", lambda path: fault!="revision")
    monkeypatch.setattr(identity, "discover_engine", lambda **kwargs: {"nodes_ready":fault!="nodes"})
    result = identity.verify_engine_identity(dict(status="LAYOUT_REVIEW_REQUIRED", layout_ready=True,
        source=str(source)), approved=True)
    assert result.get("process_evidence_passed", False) is (fault is None)
    for key in ("identity_verified", "connection_applied", "services_started", "real_generation_enabled"):
        assert result[key] is False
    assert result["status"] == ("ENGINE_PROCESS_EVIDENCE_ACCEPTED" if fault is None else "ENGINE_IDENTITY_REVIEW_REQUIRED")
