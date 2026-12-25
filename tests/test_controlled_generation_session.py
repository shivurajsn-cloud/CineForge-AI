import pytest
import controlled_generation_session as module

@pytest.mark.parametrize("approval",[False,None,1,"true"])
def test_approval(approval):
    assert module.submit_generation_session({}, {}, {}, "test",approved=approval)["status"]=="APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault,expected",[
    (None,"SUBMISSION_ACKNOWLEDGED"),
    ("digest","GENERATION_SESSION_REVIEW_REQUIRED"),
    ("identity","GENERATION_SESSION_REVIEW_REQUIRED"),
    ("grant","GENERATION_AUTHORIZATION_REVIEW_REQUIRED"),
    ("payload","GENERATION_AUTHORIZATION_REVIEW_REQUIRED"),
    ("transport","GENERATION_SESSION_REVIEW_REQUIRED"),
    ("unknown","SUBMISSION_OUTCOME_UNKNOWN"),
])
def test_integration(monkeypatch,fault,expected):
    calls=[]
    monkeypatch.setattr(module,"prepare_test_job",lambda *a,**k:
        dict(status="TEST_JOB_PREPARED",payload="{}",payload_sha256="digest"))
    def bind(*args,**kwargs):
        if fault=="identity": raise ValueError()
        return lambda: True
    monkeypatch.setattr(module,"bind_generation_target",bind)
    class Authorization:
        def authorize(self,session,prompt,**kwargs):
            assert isinstance(session,module.ReadOnlyEngineSession)
            assert kwargs["approved"] is True
            return dict(status="REJECTED" if fault=="grant" else "LOCAL_APPROVAL_CREATED",
                        payload="changed" if fault=="payload" else "{}")
    monkeypatch.setattr(module,"GenerationAuthorization",Authorization)
    def transport(**kwargs):
        if fault=="transport": raise ValueError()
        assert kwargs["verify_target"]() is True
        assert kwargs["require_arm"] is True
        assert kwargs["secret"]=="secret"
        assert kwargs["payload_sha256"]=="digest"
        return lambda payload: {}
    monkeypatch.setattr(module,"ControlledEngineTransport",transport)
    def submit(session,authorization,grant,transport,**kwargs):
        calls.append(1)
        assert kwargs["approved"] is True
        return dict(status="SUBMISSION_OUTCOME_UNKNOWN" if fault=="unknown" else "SUBMISSION_ACKNOWLEDGED",
                    submitted=None if fault=="unknown" else True)
    monkeypatch.setattr(module,"submit_approved_job",submit)
    report=module.submit_generation_session({}, {},dict(secret="secret",
        payload_sha256="wrong" if fault=="digest" else "digest"),"test",approved=True)
    assert report["status"]==expected
    assert len(calls)==int(fault in (None,"unknown"))

@pytest.mark.parametrize("endpoint",["/prompt","/history","/upload/image","/queue?x=1"])
def test_query_restrictions(endpoint):
    with pytest.raises(PermissionError):
        module.GenerationReadSession(lambda:True).query(endpoint)

@pytest.mark.parametrize("fault",[None,"before","after","status","size","json"])
def test_query(monkeypatch,fault):
    checks=[]
    def verify():
        checks.append(1)
        return fault!="before" and not (fault=="after" and len(checks)>1)
    class Response:
        status=500 if fault=="status" else 200
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,n):
            return b"x"*n if fault=="size" else b"[]" if fault=="json" else b"{}"
    class Opener:
        def open(self,url,timeout):
            assert url=="http://127.0.0.1:8188/queue"
            assert timeout==10
            return Response()
    monkeypatch.setattr(module,"build_opener",lambda *args:Opener())
    def full_verify():
        return True
    full_verify.listener_only=verify
    session=module.GenerationReadSession(full_verify)
    if fault is None:
        assert session.query("/queue")=={}
    else:
        with pytest.raises(RuntimeError):
            session.query("/queue")


def test_initial_full_verification_required():
    def full(): return False
    full.listener_only=lambda: True
    with pytest.raises(RuntimeError):
        module.GenerationReadSession(full)

def test_full_and_lightweight_checks_separated(monkeypatch):
    calls=[]
    def full():
        calls.append("full")
        return True
    def light():
        calls.append("light")
        return True
    full.listener_only=light
    class Response:
        status=200
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,n): return b"{}"
    class Opener:
        def open(self,*args,**kwargs): return Response()
    monkeypatch.setattr(module,"build_opener",lambda *args: Opener())
    session=module.GenerationReadSession(full)
    assert session.query("/queue")=={}
    assert session.query("/system_stats")=={}
    assert calls==["full","light","light","light","light"]
