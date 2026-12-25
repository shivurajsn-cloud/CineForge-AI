import os
import sys
from types import SimpleNamespace
import pytest
import controlled_generation_engine_launcher as module
from controlled_engine_handoff import receive_handoff

@pytest.mark.parametrize("approval",[False,None,1,"true"])
def test_approval(approval):
    report,private=module.launch_generation_engine({}, "test",approved=approval)
    assert report["status"]=="APPROVAL_REQUIRED"
    assert report["process_spawned"] is False
    assert private is None

@pytest.mark.parametrize("fault,expected",[
    (None,"GENERATION_ENGINE_AWAITING_VERIFICATION"),
    ("busy","EXISTING_ENGINE_REVIEW_REQUIRED"),
    ("source","GENERATION_STARTUP_REVIEW_REQUIRED"),
    ("gpu","GPU_RUNTIME_REVIEW_REQUIRED"),
    ("config","MODEL_CONFIG_REVIEW_REQUIRED"),
    ("spawn","GENERATION_STARTUP_REVIEW_REQUIRED"),
    ("late_busy","EXISTING_ENGINE_REVIEW_REQUIRED"),
])
def test_launch(tmp_path,monkeypatch,fault,expected):
    root=tmp_path.resolve()
    source=root/"source"/"ComfyUI"
    source.mkdir(parents=True)
    layout=dict(status="LAYOUT_REVIEW_REQUIRED",layout_ready=True,source=str(source),
                site_packages=str(root/"deps"/"site-packages"))
    monkeypatch.setattr(module,"SANDBOX",root)
    monkeypatch.setattr(module,"verify_source",lambda p: fault!="source")
    monkeypatch.setattr(module,"probe_recovered_runtime",lambda *a,**k:
        dict(runtime_compatible=fault!="gpu",gpu_capacity_preliminary_passed=True))
    monkeypatch.setattr(module,"configure_external_models",lambda *a,**k:
        dict(configuration_created=fault!="config",configuration=str(root/"config"/"extra_model_paths.yaml")))
    checks=[]
    def connections(**kwargs):
        checks.append(1)
        return [SimpleNamespace(laddr=SimpleNamespace(port=8188))] if fault=="busy" or (fault=="late_busy" and len(checks)>1) else []
    monkeypatch.setitem(sys.modules,"psutil",SimpleNamespace(net_connections=connections, Process=lambda pid: SimpleNamespace(create_time=lambda: 100.0)))
    calls=[]
    received=[]
    def spawn(argv,**kwargs):
        fd=kwargs["pass_fds"][0]
        calls.append(fd)
        assert argv[-1]==str(fd)
        assert argv[3]=="--approved-single-generation-start"
        assert kwargs["cwd"]==str(source)
        assert kwargs["env"]["HF_HUB_OFFLINE"]=="1"
        assert "PYTHONPATH" not in kwargs["env"]
        received.append(receive_handoff(os.dup(fd),approved=True))
        if fault=="spawn": raise OSError("mock failure")
        return SimpleNamespace(pid=12345)
    monkeypatch.setattr(module.subprocess,"Popen",spawn)
    report,private=module.launch_generation_engine(layout,"test",approved=True)
    assert report["status"]==expected
    assert report["submitted"] is False
    assert report["real_generation_enabled"] is False
    if fault is None:
        assert report["process_spawned"] is True
        assert private==received[0]
        assert report["pid"]==12345
        assert report["process_create_time"]==100.0
        assert report["configuration"]==str(root/"config"/"extra_model_paths.yaml")
        assert report["handoff_descriptor"]==calls[0]
    else:
        assert report["process_spawned"] is False
        assert private is None
    assert len(calls)==int(fault in (None,"spawn"))
    for fd in calls:
        with pytest.raises(OSError):
            os.fstat(fd)
