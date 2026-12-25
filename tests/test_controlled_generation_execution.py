import pytest
import controlled_generation_execution as module

@pytest.mark.parametrize("fault,expected",[
    (None,"VIDEO_OUTPUT_VERIFIED"),
    ("approval","APPROVAL_REQUIRED"),
    ("timeout_input","INVALID_POLL_TIMEOUT"),
    ("identity","ENGINE_REVIEW_REQUIRED"),
    ("submission","SUBMISSION_OUTCOME_UNKNOWN"),
    ("rejected","GENERATION_SESSION_REVIEW_REQUIRED"),
    ("failed","GENERATION_FAILED"),
    ("history","GENERATION_HISTORY_REVIEW_REQUIRED"),
    ("timeout","GENERATION_POLL_TIMEOUT"),
    ("output","VIDEO_OUTPUT_REVIEW_REQUIRED"),
    ("replaced","ENGINE_REVIEW_REQUIRED"),
])
def test_execution(monkeypatch,fault,expected):
    calls=[]
    clock=[0]
    def listener():
        return fault!="identity" and not (fault=="replaced" and "history" in calls)
    def verifier(): return True
    verifier.listener_only=listener
    monkeypatch.setattr(module,"bind_generation_target",lambda *a,**k:verifier)
    def submit(*a,**k):
        calls.append("submit")
        if fault=="submission": raise RuntimeError()
        if fault=="rejected":
            return {"status":"GENERATION_SESSION_REVIEW_REQUIRED","submitted":False}
        return {"status":"SUBMISSION_ACKNOWLEDGED","submitted":True,"prompt_id":"test"}
    monkeypatch.setattr(module,"submit_generation_session",submit)
    class History:
        def __init__(self,*a,**k): pass
        def status(self):
            calls.append("history")
            if fault=="history": raise RuntimeError()
            if fault=="failed": return {"status":"GENERATION_FAILED"}
            if fault=="timeout" or calls.count("history")==1:
                return {"status":"GENERATION_PENDING_OR_RUNNING"}
            return {"status":"GENERATION_COMPLETED","completed":True}
    monkeypatch.setattr(module,"GenerationHistory",History)
    def output(*a,**k):
        calls.append("output")
        return {"status":"VIDEO_OUTPUT_VERIFIED","verified":fault!="output"}
    monkeypatch.setattr(module,"verify_generation_output",output)
    monkeypatch.setattr(module.time,"monotonic",lambda:clock[0])
    def sleep(seconds): clock[0]+=seconds
    monkeypatch.setattr(module.time,"sleep",sleep)
    result=module.execute_generation({}, {}, {"secret":"test"}, "test",
        approved=fault!="approval",timeout_seconds=0 if fault=="timeout_input" else 10)
    assert result["status"]==expected
    assert result["verified"] is (fault is None)
    assert result["automatic_retry"] is False
    assert calls.count("submit")== (0 if fault in ("approval","timeout_input","identity") else 1)
    assert calls.count("output")== (1 if fault in (None,"output") else 0)
