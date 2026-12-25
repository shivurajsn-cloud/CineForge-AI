import json
from io import BytesIO
from types import SimpleNamespace
import pytest
import recovered_engine_discovery as engine

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(monkeypatch, approval):
    monkeypatch.setattr(engine, "connection_plan", lambda: pytest.fail("Unexpected probe"))
    assert engine.discover_engine(approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "missing", "unreachable", "invalid", "http", "timeout"])
def test_discovery(monkeypatch, fault):
    monkeypatch.setattr(engine, "connection_plan", lambda: {
        "status": "UNREACHABLE" if fault == "unreachable" else "LOCAL_ENGINE_CANDIDATE"})
    nodes = dict.fromkeys(engine.REQUIRED_NODES, {})
    if fault == "missing":
        nodes.pop("LoadImage")
    class Response(BytesIO):
        status = 500 if fault == "http" else 200
    def open_local(url, timeout):
        assert url == "http://127.0.0.1:8188/object_info"
        assert timeout == 10
        if fault == "timeout":
            raise TimeoutError()
        return Response(b"invalid" if fault == "invalid" else json.dumps(nodes).encode())
    monkeypatch.setattr(engine, "build_opener", lambda *args: SimpleNamespace(open=open_local))
    result = engine.discover_engine(approved=True)
    assert result["nodes_ready"] is (fault is None)
    for key in ("identity_verified", "connection_applied", "services_started", "real_generation_enabled"):
        assert result[key] is False
    if fault is None:
        assert result["status"] == "ENGINE_IDENTITY_REVIEW_REQUIRED"
    elif fault == "missing":
        assert result["missing_nodes"] == ["LoadImage"]
        assert result["status"] == "ENGINE_NODES_REVIEW_REQUIRED"
    else:
        assert result["status"] == "ENGINE_DISCOVERY_REVIEW_REQUIRED"
