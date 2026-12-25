import pytest
from fastapi.testclient import TestClient
from app import app, attach_recovered_engine_session
from recovered_engine_session import ReadOnlyEngineSession

@pytest.fixture
def client():
    previous = getattr(app.state, "recovered_engine_session", None)
    app.state.recovered_engine_session = None
    try:
        yield TestClient(app)
    finally:
        app.state.recovered_engine_session = previous

def test_no_session(client):
    response = client.get("/api/backend/recovered-session")
    assert response.status_code == 200
    assert response.json()["status"] == "SESSION_NOT_ATTACHED"
    assert response.json()["connection_applied"] is False

def test_invalid_attachment(client):
    with pytest.raises(TypeError):
        attach_recovered_engine_session(app, object())

@pytest.mark.parametrize("fault", [None, "invalid", "unavailable"])
def test_attached_session(client, monkeypatch, fault):
    session = ReadOnlyEngineSession({}, {})
    def query(endpoint):
        assert endpoint == "/queue"
        if fault == "unavailable":
            raise RuntimeError("mock unavailable")
        return {"queue_running": [], "queue_pending": None if fault else [1]}
    monkeypatch.setattr(session, "query", query)
    attach_recovered_engine_session(app, session)
    data = client.get("/api/backend/recovered-session").json()
    assert data["connection_applied"] is (fault is None)
    assert data["real_generation_enabled"] is False
    assert data["read_only"] is True
    if fault is None:
        assert data["running_count"] == 0
        assert data["pending_count"] == 1
    else:
        assert data["status"] == "SESSION_REVIEW_REQUIRED"

@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_no_http_mutation(client, method):
    assert client.request(method, "/api/backend/recovered-session").status_code == 405
