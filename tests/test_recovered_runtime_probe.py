import json
from types import SimpleNamespace
import pytest
import recovered_runtime_probe as probe

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(monkeypatch, approval):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected subprocess")
    monkeypatch.setattr(probe.subprocess, "run", forbidden)
    assert probe.probe_recovered_runtime(None, approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "cpu", "import", "path", "timeout", "outside_origin", "missing_origin"])
def test_probe(monkeypatch, tmp_path, fault):
    root = tmp_path / "sandbox"
    path = root / "workspace" / "site-packages"
    path.mkdir(parents=True)
    monkeypatch.setattr(probe, "SANDBOX", root)
    evidence = dict(python="3.13.18", architecture="x86_64",
                    torch="2.14.1+cu130", cuda="13.0",
                    gpu_available=fault != "cpu", probe_ok=True,
                    imports=dict.fromkeys(probe.PACKAGES, True))
    origins = {}
    for name in probe.PACKAGES:
        origin = path / (name + ".py")
        origin.write_text("# fixture")
        origins[name] = str(origin)
    evidence["origins"] = origins
    if fault == "outside_origin":
        outside = tmp_path / "outside.py"
        outside.write_text("# fixture")
        origins["torch"] = str(outside)
    if fault == "missing_origin":
        del origins["torch"]
    if fault == "import":
        evidence["imports"]["torchvision"] = False
    def run(args, **kwargs):
        assert fault != "path"
        assert "-I" in args and "-B" in args
        assert kwargs["timeout"] == 180
        assert kwargs["env"]["PIP_NO_INDEX"] == "1"
        if fault == "timeout":
            raise probe.subprocess.TimeoutExpired(args, 180)
        return SimpleNamespace(stdout=json.dumps(evidence))
    monkeypatch.setattr(probe.subprocess, "run", run)
    layout = dict(status="LAYOUT_REVIEW_REQUIRED", layout_ready=True,
                  site_packages=str(tmp_path if fault == "path" else path))
    result = probe.probe_recovered_runtime(layout, approved=True)
    assert result["status"] == {None:"RUNTIME_VERIFIED", "cpu":"CPU_PREVIEW_ONLY",
        "import":"IMPORT_REVIEW_REQUIRED", "path":"RUNTIME_PROBE_REVIEW_REQUIRED",
        "timeout":"RUNTIME_PROBE_REVIEW_REQUIRED", "outside_origin":"IMPORT_REVIEW_REQUIRED",
        "missing_origin":"IMPORT_REVIEW_REQUIRED"}[fault]
    assert result["runtime_compatible"] is (fault is None)
    assert result["services_started"] is False
    assert result["real_generation_enabled"] is False
