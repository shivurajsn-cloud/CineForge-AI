import sys
from pathlib import Path
from types import SimpleNamespace as NS
import pytest
import recovered_guarded_engine_launcher as launcher

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    assert launcher.launch_guarded_engine(None, approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "busy", "source", "gpu", "config", "spawn"])
def test_launch(monkeypatch, tmp_path, fault):
    root = tmp_path / "sandbox"
    source = root / "workspace" / "ComfyUI"
    source.mkdir(parents=True)
    monkeypatch.setattr(launcher, "SANDBOX", root)
    monkeypatch.setitem(sys.modules, "psutil", NS(net_connections=lambda **kw:
        [NS(laddr=NS(port=8188))] if fault=="busy" else []))
    monkeypatch.setattr(launcher, "verify_source", lambda path: fault!="source")
    monkeypatch.setattr(launcher, "probe_recovered_runtime", lambda *a, **kw:
        dict(runtime_compatible=True, gpu_capacity_preliminary_passed=fault!="gpu"))
    monkeypatch.setattr(launcher, "configure_external_models", lambda *a, **kw:
        dict(configuration_created=fault!="config", configuration="/mock/config.yaml"))
    calls = []
    def spawn(args, **kwargs):
        calls.append(args)
        assert kwargs["cwd"] == str(source)
        assert kwargs["env"]["HF_HUB_OFFLINE"] == "1"
        assert "--approved-isolated-start" in args
        if fault=="spawn":
            raise OSError("mock failure")
        return NS(pid=123)
    monkeypatch.setattr(launcher.subprocess, "Popen", spawn)
    result = launcher.launch_guarded_engine(dict(status="LAYOUT_REVIEW_REQUIRED",
        layout_ready=True, source=str(source), site_packages="/mock/site-packages"), approved=True)
    assert result["process_spawned"] is (fault is None)
    assert len(calls) == (1 if fault in (None, "spawn") else 0)
    for key in ("services_started", "identity_verified", "connection_applied", "real_generation_enabled"):
        assert result[key] is False
    if fault is None:
        assert result["pid"] == 123
        assert Path(result["log"]).is_file()
        assert result["status"] == "ENGINE_SPAWNED_AWAITING_VERIFICATION"
