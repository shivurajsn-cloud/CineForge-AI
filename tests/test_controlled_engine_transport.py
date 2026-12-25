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
