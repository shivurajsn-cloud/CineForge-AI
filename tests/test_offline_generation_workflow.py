import pytest
import offline_generation_workflow as module

@pytest.mark.parametrize("fault,expected,count",[
    (None,"VIDEO_OUTPUT_VERIFIED",5),
    ("approval","APPROVAL_REQUIRED",0),
    ("prompt","TEST_JOB_REVIEW_REQUIRED",1),
    ("cpu","CPU_PREVIEW_ONLY",2),
    ("runtime","INCOMPATIBLE_RUNTIME",2),
    ("recovery","OFFLINE_RECOVERY_REVIEW_REQUIRED",3),
    ("layout","COMPONENT_PATH_REVIEW_REQUIRED",4),
    ("generation","GENERATION_FAILED",5),
    ("exception","OFFLINE_GENERATION_REVIEW_REQUIRED",5),
])
def test_offline_workflow(monkeypatch,fault,expected,count):
    calls=[]
    def prepare(prompt,*,approved):
        assert approved is True
        calls.append("prompt")
        return {"status":"INVALID_PROMPT" if fault=="prompt" else "TEST_JOB_PREPARED"}
    def runtime():
        calls.append("runtime")
        return {"status":"CPU_PREVIEW_ONLY" if fault=="cpu" else
                "INCOMPATIBLE_RUNTIME" if fault=="runtime" else "RECOVERY_PREFLIGHT_REQUIRED",
                "runtime_compatible":fault not in ("cpu","runtime")}
    def recover(*,approved):
        assert approved is True
        calls.append("recovery")
        return {"status":"COMPONENT_REVIEW_REQUIRED" if fault=="recovery" else "ISOLATED_COMPONENTS_RESTORED"}
    def layout(report,*,approved):
        assert approved is True
        assert report["status"]=="ISOLATED_COMPONENTS_RESTORED"
        calls.append("layout")
        return {"status":"LAYOUT_REVIEW_REQUIRED","layout_ready":fault!="layout"}
    def generate(layout,prompt,*,approved):
        assert approved is True
        assert layout["layout_ready"] is True
        calls.append("generation")
        if fault=="exception": raise RuntimeError()
        return {"status":"GENERATION_FAILED" if fault=="generation" else "VIDEO_OUTPUT_VERIFIED",
                "submitted":True,"verified":fault!="generation","automatic_retry":False}
    for name,fn in [("prepare_test_job",prepare),("plan_recovery",runtime),
                    ("recover_isolated_components",recover),("assemble_recovered_layout",layout),
                    ("start_and_generate",generate)]:
        monkeypatch.setattr(module,name,fn)
    result=module.run_offline_generation("test",approved=fault!="approval")
    assert result["status"]==expected
    assert result["verified"] is (fault is None)
    assert result["sandbox_only"] is True
    assert result["production_recovery_allowed"] is False
    assert result["overwrite_allowed"] is False
    assert result["automatic_retry"] is False
    assert calls==["prompt","runtime","recovery","layout","generation"][:count]
    if fault=="exception":
        assert result["submitted"] is None
        assert result["process_spawned"] is None
