import pytest
import controlled_generation_startup as module

@pytest.mark.parametrize("fault,expected",[
    (None,"VIDEO_OUTPUT_VERIFIED"),
    ("approval","APPROVAL_REQUIRED"),
    ("invalid_timeout","INVALID_STARTUP_TIMEOUT"),
    ("busy","EXISTING_ENGINE_REVIEW_REQUIRED"),
    ("launch_error","ENGINE_STARTUP_OUTCOME_UNKNOWN"),
    ("private","ENGINE_AUTHORIZATION_REVIEW_REQUIRED"),
    ("identity","ENGINE_IDENTITY_REVIEW_REQUIRED"),
    ("timeout","ENGINE_STARTUP_TIMEOUT"),
    ("binding","GENERATION_STARTUP_REVIEW_REQUIRED"),
    ("execution","GENERATION_FAILED"),
])
def test_startup(monkeypatch,fault,expected):
    calls=[]
    clock=[0]
    def launch(*a,**k):
        calls.append("launch")
        assert k["approved"] is True
        if fault=="launch_error": raise RuntimeError()
        if fault=="busy":
            return {"status":"EXISTING_ENGINE_REVIEW_REQUIRED","process_spawned":False},None
        return {"status":"GENERATION_ENGINE_AWAITING_VERIFICATION",
                "process_spawned":True,"pid":123},None if fault=="private" else {"secret":"test"}
    def bind(*a,**k):
        if fault=="binding": raise RuntimeError()
        def verify(): return fault!="identity"
        verify.listener_only=lambda: fault!="timeout" and clock[0]>=2
        return verify
    def execute(*a,**k):
        calls.append("execute")
        assert k["approved"] is True
        return {"status":"GENERATION_FAILED" if fault=="execution" else "VIDEO_OUTPUT_VERIFIED",
                "submitted":True,"verified":fault!="execution","automatic_retry":False}
    monkeypatch.setattr(module,"launch_generation_engine",launch)
    monkeypatch.setattr(module,"bind_generation_target",bind)
    monkeypatch.setattr(module,"execute_generation",execute)
    monkeypatch.setattr(module.time,"monotonic",lambda:clock[0])
    def sleep(seconds): clock[0]+=seconds
    monkeypatch.setattr(module.time,"sleep",sleep)
    result=module.start_and_generate({},"test",approved=fault!="approval",
        startup_timeout_seconds=0 if fault=="invalid_timeout" else 6)
    assert result["status"]==expected
    assert result["automatic_retry"] is False
    assert result["verified"] is (fault is None)
    assert calls.count("launch")== (0 if fault in ("approval","invalid_timeout") else 1)
    assert calls.count("execute")== (1 if fault in (None,"execution") else 0)
