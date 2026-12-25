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

@pytest.mark.parametrize("memory,passed", [
    ({}, False),
    ({"gpu_available": True, "total_bytes": 14*1024**3, "free_bytes": 4*1024**3}, True),
    ({"gpu_available": True, "total_bytes": 14*1024**3, "free_bytes": 1}, False),
    ({"gpu_available": True, "total_bytes": 1, "free_bytes": 2}, False)])
def test_gpu_memory_integration(monkeypatch, tmp_path, memory, passed):
    root = tmp_path / "sandbox"
    path = root / "workspace" / "site-packages"
    path.mkdir(parents=True)
    monkeypatch.setattr(probe, "SANDBOX", root)
    origins = {}
    for name in probe.PACKAGES:
        origin = path / (name + ".py")
        origin.write_text("# fixture")
        origins[name] = str(origin)
    evidence = dict(python="3.13.18", architecture="x86_64",
        torch="2.14.1+cu130", cuda="13.0", gpu_available=True, probe_ok=True,
        imports=dict.fromkeys(probe.PACKAGES, True), origins=origins, gpu_memory=memory)
    monkeypatch.setattr(probe.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=json.dumps(evidence)))
    result = probe.probe_recovered_runtime(dict(status="LAYOUT_REVIEW_REQUIRED",
        layout_ready=True, site_packages=str(path)), approved=True)
    assert result["gpu_capacity_preliminary_passed"] is passed
    assert result["gpu_capacity"]["capacity_verified"] is False
    assert result["production_recovery_allowed"] is False
    assert result["real_generation_enabled"] is False


@pytest.mark.parametrize("fault",[None,"system_av","outside","symlink","numeric_check","symlink_root","missing_root"])
def test_hybrid_origins(monkeypatch,tmp_path,fault):
    root=tmp_path/"sandbox"
    path=root/"workspace"/"site-packages"
    path.mkdir(parents=True)
    system=tmp_path/"system"
    system.mkdir()
    monkeypatch.setattr(probe,"SANDBOX",root)
    monkeypatch.setattr(probe,"SYSTEM_ROOTS",(str(system),))
    origins={}
    for name in probe.PACKAGES:
        origin=(path if name=="av" else system)/(name+".py")
        origin.write_text("# fixture")
        origins[name]=str(origin)
    if fault=="system_av":
        origin=system/"av.py"
        origin.write_text("# fixture")
        origins["av"]=str(origin)
    if fault in ("outside","symlink"):
        outside=tmp_path/"outside.py"
        outside.write_text("# fixture")
        if fault=="symlink":
            link=system/"alias.py"
            link.symlink_to(outside)
            origins["torch"]=str(link)
        else:
            origins["torch"]=str(outside)
    if fault in ("symlink_root","missing_root"):
        alias=tmp_path/"untrusted_root"
        if fault=="symlink_root":
            alias.symlink_to(system,target_is_directory=True)
        monkeypatch.setattr(probe,"SYSTEM_ROOTS",(str(alias),))
    evidence=dict(python="3.13.18",architecture="x86_64",
        torch="2.14.1+cu130",cuda="13.0",gpu_available=True,probe_ok=True,
        imports=dict.fromkeys(probe.PACKAGES,True),origins=origins)
    if fault=="numeric_check":
        evidence["imports"]["torch"]=1
    def run(args,**kwargs):
        assert json.loads(args[-1])==list(probe.SYSTEM_ROOTS)
        return SimpleNamespace(stdout=json.dumps(evidence))
    monkeypatch.setattr(probe.subprocess,"run",run)
    result=probe.probe_recovered_runtime(dict(status="LAYOUT_REVIEW_REQUIRED",
        layout_ready=True,site_packages=str(path)),approved=True)
    assert result["runtime_compatible"] is (fault is None)
    assert result["real_generation_enabled"] is False


@pytest.mark.parametrize("fault",[None,"system_av","outside","missing"])
def test_actual_engine_import_origins(monkeypatch,tmp_path,fault):
    import importlib
    root=tmp_path/"recovered"
    system=tmp_path/"system"
    root.mkdir()
    system.mkdir()
    monkeypatch.setattr(probe,"SYSTEM_ROOTS",(str(system),))
    origins={}
    for name in probe.PACKAGES:
        path=(root if name=="av" else system)/(name+".py")
        path.write_text("# fixture")
        origins[name]=path
    if fault=="system_av":
        origins["av"]=system/"av.py"
        origins["av"].touch()
    if fault=="outside":
        origins["torch"]=tmp_path/"outside.py"
        origins["torch"].touch()
    def load(name):
        if fault=="missing" and name=="av":
            raise ImportError("missing fixture")
        return SimpleNamespace(__file__=str(origins[name]))
    monkeypatch.setattr(importlib,"import_module",load)
    if fault is None:
        assert probe.verify_engine_imports(root) is True
    else:
        with pytest.raises((ValueError,ImportError)):
            probe.verify_engine_imports(root)
