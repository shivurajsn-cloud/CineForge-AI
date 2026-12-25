from io import BytesIO
from types import SimpleNamespace as NS
import pytest
import recovered_engine_session as session

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(monkeypatch, approval):
    monkeypatch.setattr(session, "launch_guarded_engine", lambda *a, **kw: pytest.fail("unexpected launch"))
    result, client = session.open_engine_session({}, approved=approval)
    assert result["status"] == "APPROVAL_REQUIRED"
    assert client is None

@pytest.mark.parametrize("fault", [None, "launch", "verify"])
def test_open(monkeypatch, fault):
    monkeypatch.setattr(session, "launch_guarded_engine", lambda *a, **kw:
        dict(process_spawned=fault!="launch", status="MOCK"))
    monkeypatch.setattr(session, "verify_started_engine", lambda *a, **kw:
        dict(startup_verified=fault!="verify"))
    result, client = session.open_engine_session({}, approved=True)
    assert result["connection_applied"] is (fault is None)
    assert result["real_generation_enabled"] is False
    assert (client is not None) is (fault is None)

@pytest.mark.parametrize("endpoint", ["/prompt", "/upload/image", "/queue?delete=1", "//example.com"])
def test_blocked(monkeypatch, endpoint):
    monkeypatch.setattr(session, "verify_started_engine", lambda *a, **kw: pytest.fail("unexpected verification"))
    with pytest.raises(PermissionError):
        session.ReadOnlyEngineSession({}, {}).query(endpoint)

@pytest.mark.parametrize("fault", [None, "verify", "http", "json", "array"])
def test_query(monkeypatch, fault):
    monkeypatch.setattr(session, "verify_started_engine", lambda *a, **kw:
        dict(startup_verified=fault!="verify"))
    class Response(BytesIO):
        status = 500 if fault=="http" else 200
    def open_local(url, timeout):
        assert fault!="verify"
        assert url=="http://127.0.0.1:8188/queue"
        return Response(b"invalid" if fault=="json" else b"[]" if fault=="array" else b'{"queue_running":[]}')
    monkeypatch.setattr(session, "build_opener", lambda *a: NS(open=open_local))
    client = session.ReadOnlyEngineSession({}, {})
    if fault is None:
        assert client.query("/queue")=={"queue_running":[]}
    else:
        with pytest.raises((RuntimeError, ValueError)):
            client.query("/queue")
