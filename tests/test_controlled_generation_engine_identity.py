import sys
from pathlib import Path
from types import SimpleNamespace
import pytest
import controlled_generation_engine_identity as module

@pytest.mark.parametrize("approval",[False,None,1,"true"])
def test_approval(approval):
    with pytest.raises(PermissionError):
        module.bind_generation_target({}, {}, approved=approval)

@pytest.mark.parametrize("pid",[None,True,0,-1,"123"])
def test_invalid_pid(pid):
    with pytest.raises(ValueError):
        module.bind_generation_target({},dict(status="GENERATION_ENGINE_AWAITING_VERIFICATION",
            process_spawned=True,pid=pid),approved=True)

@pytest.mark.parametrize("fault",[None,"pid","time","stopped","cwd","entry","executable","packages","config","fd","evidence","exception"])
def test_target(tmp_path,monkeypatch,fault):
    source=tmp_path.resolve()
    packages=str(source/"site-packages")
    layout=dict(source=str(source),site_packages=packages)
    launch=dict(status="GENERATION_ENGINE_AWAITING_VERIFICATION",process_spawned=True,pid=123,process_create_time=100,
                configuration=str(source/"extra_model_paths.yaml"),handoff_descriptor=4)
    state=dict(started=100,running=True,cwd=str(source),argv=[sys.executable,"-B",
        str(Path(module.__file__).resolve().with_name("controlled_generation_engine_entry.py")),
        "--approved-single-generation-start",packages,str(source/"extra_model_paths.yaml"),"4"])
    class Process:
        def create_time(self): return state["started"]
        def is_running(self): return state["running"]
        def cwd(self): return state["cwd"]
        def cmdline(self): return state["argv"]
    monkeypatch.setitem(sys.modules,"psutil",SimpleNamespace(Process=lambda pid: Process()))
    def evidence(*args,**kwargs):
        if fault=="exception": raise RuntimeError("mock")
        return dict(status="ENGINE_PROCESS_EVIDENCE_ACCEPTED",process_evidence_passed=fault!="evidence",
                    pid=999 if fault=="pid" else 123)
    monkeypatch.setattr(module,"verify_engine_identity",evidence)
    verify=module.bind_generation_target(layout,launch,approved=True)
    if fault=="time": state["started"]=101
    if fault=="stopped": state["running"]=False
    if fault=="cwd": state["cwd"]=str(source.parent)
    for name,index in (("entry",2),("executable",0),("packages",4),("config",5),("fd",6)):
        if fault==name: state["argv"][index]=str(source.parent/"extra_model_paths.yaml") if name=="config" else "5" if name=="fd" else "invalid"
    assert verify() is (fault is None)

def test_missing_launch():
    with pytest.raises(ValueError):
        module.bind_generation_target({}, {}, approved=True)
