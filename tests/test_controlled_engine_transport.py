import hashlib
import pytest
import controlled_engine_transport as module

PAYLOAD = '{"prompt":{}}'
SECRET = "a"*64

def make(**changes):
    args = dict(secret=SECRET,payload_sha256=hashlib.sha256(PAYLOAD.encode()).hexdigest(),
                verify_target=lambda: True,approved=True)
    args.update(changes)
    return module.ControlledEngineTransport(**args)

@pytest.mark.parametrize("approval", [False,None,1,"true"])
def test_approval(approval):
    with pytest.raises(PermissionError):
        make(approved=approval)

@pytest.mark.parametrize("changes", [{"secret":"bad"},{"payload_sha256":"bad"},{"verify_target":None}])
def test_configuration(changes):
    with pytest.raises(ValueError):
        make(**changes)

@pytest.mark.parametrize("fault", [None,"payload","identity","timeout","status","size","json"])
def test_transport(monkeypatch,fault):
    calls=[]
    class Response:
        status=500 if fault=="status" else 200
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,n):
            assert n==65537
            return b"x"*65537 if fault=="size" else b"[]" if fault=="json" else b'{"prompt_id":"test"}'
    class Opener:
        def open(self,request,timeout):
            calls.append(request)
            assert request.full_url=="http://127.0.0.1:8188/prompt"
            assert request.get_method()=="POST"
            assert request.get_header("Authorization")=="Bearer "+SECRET
            assert request.data==PAYLOAD.encode()
            assert timeout==15
            if fault=="timeout": raise TimeoutError()
            return Response()
    def opener(proxy,redirect):
        assert proxy.proxies=={}
        assert isinstance(redirect,module.NoRedirect)
        return Opener()
    monkeypatch.setattr(module,"build_opener",opener)
    transport=make(verify_target=lambda: fault!="identity")
    if fault is None:
        assert transport(PAYLOAD)=={"prompt_id":"test"}
    else:
        with pytest.raises((ValueError,PermissionError,TimeoutError,RuntimeError)):
            transport(PAYLOAD+" " if fault=="payload" else PAYLOAD)
    if fault in ("payload","identity"):
        assert calls==[]
    else:
        assert len(calls)==1
        with pytest.raises(PermissionError):
            transport(PAYLOAD)
        assert len(calls)==1


@pytest.mark.parametrize("fault",[None,"timeout","status","size","json","denied","identity"])
def test_authenticated_arm_transport(monkeypatch,fault):
    calls=[]
    class Response:
        def __init__(self,arm): self.arm=arm
        @property
        def status(self): return 403 if self.arm and fault=="status" else 200
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,n):
            assert n==65537
            if not self.arm: return b'{"prompt_id":"test"}'
            if fault=="size": return b"x"*n
            if fault=="json": return b"[]"
            if fault=="denied": return b'{"armed":false}'
            return b'{"armed":true}'
    class Opener:
        def open(self,request,timeout):
            calls.append(request.full_url)
            assert request.get_method()=="POST"
            assert request.get_header("Authorization")=="Bearer "+SECRET
            assert request.data==PAYLOAD.encode()
            assert timeout==15
            arm=request.full_url.endswith("/cineforge/arm")
            if arm and fault=="timeout": raise TimeoutError()
            return Response(arm)
    monkeypatch.setattr(module,"build_opener",lambda *args:Opener())
    transport=make(require_arm=True,verify_target=lambda: fault!="identity")
    if fault is None:
        assert transport(PAYLOAD)=={"prompt_id":"test"}
    else:
        with pytest.raises((RuntimeError,TimeoutError,PermissionError)):
            transport(PAYLOAD)
    expected=[] if fault=="identity" else ["http://127.0.0.1:8188/cineforge/arm"]
    if fault is None: expected.append("http://127.0.0.1:8188/prompt")
    assert calls==expected
    with pytest.raises(PermissionError):
        transport(PAYLOAD)
    assert calls==expected


@pytest.mark.parametrize("ack,listener_ok",[
    (b'{"armed":1}',True),
    (b'{"armed":1.0}',True),
    (b'{"armed":"true"}',True),
    (b'{"armed":null}',True),
    (b'{"armed":true,"extra":true}',True),
    (b'{"armed":true}',False),
    (b'{"armed":true}',True),
])
def test_strict_arm_and_listener(monkeypatch,ack,listener_ok):
    calls=[]
    checks=[]
    class Response:
        status=200
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,n): return ack if len(calls)==1 else b'{"prompt_id":"test"}'
    class Opener:
        def open(self,request,timeout):
            calls.append(request.full_url)
            return Response()
    def verify():
        checks.append("full")
        return True
    def listener():
        checks.append("listener")
        return listener_ok
    verify.listener_only=listener
    monkeypatch.setattr(module,"build_opener",lambda *args:Opener())
    transport=make(require_arm=True,verify_target=verify)
    valid=ack==b'{"armed":true}'
    if valid and listener_ok:
        assert transport(PAYLOAD)=={"prompt_id":"test"}
    else:
        with pytest.raises((RuntimeError,PermissionError)):
            transport(PAYLOAD)
    assert checks==(["full","listener"] if valid else ["full"])
    assert calls==["http://127.0.0.1:8188/cineforge/arm"]+(
        ["http://127.0.0.1:8188/prompt"] if valid and listener_ok else [])
    with pytest.raises(PermissionError):
        transport(PAYLOAD)
