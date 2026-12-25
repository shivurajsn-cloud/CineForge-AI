from types import SimpleNamespace as NS
import pytest
import app
import recovered_engine_integration as integration

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    assert integration.integrate_recovered_engine(None, approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "existing", "recovery", "layout", "engine", "queue", "attach"])
def test_sequence(monkeypatch, fault):
    application = NS(state=NS(recovered_engine_session=object() if fault=="existing" else None))
    calls = []
    def recovery(**kwargs):
        calls.append("recovery")
        assert kwargs["approved"] is True
        return dict(status="FAILED" if fault=="recovery" else "ISOLATED_COMPONENTS_RESTORED")
    def layout(report, **kwargs):
        calls.append("layout")
        return dict(status="LAYOUT_REVIEW_REQUIRED", layout_ready=fault!="layout")
    def query(endpoint):
        calls.append("queue")
        assert endpoint=="/queue"
        return dict(queue_running=[1] if fault=="queue" else [], queue_pending=[])
    session = NS(query=query)
    def engine(layout, **kwargs):
        calls.append("engine")
        return dict(status="READ_ONLY_SESSION_READY", connection_applied=fault!="engine"), session
    def attach(application, client):
        calls.append("attach")
        if fault=="attach":
            raise RuntimeError("mock failure")
        application.state.recovered_engine_session = client
    monkeypatch.setattr(integration, "recover_isolated_components", recovery)
    monkeypatch.setattr(integration, "assemble_recovered_layout", layout)
    monkeypatch.setattr(integration, "open_engine_session", engine)
    monkeypatch.setattr(app, "attach_recovered_engine_session", attach)
    result = integration.integrate_recovered_engine(application, approved=True)
    assert result["connection_applied"] is (fault is None)
    assert result["real_generation_enabled"] is False
    assert result["production_recovery_allowed"] is False
    sequence = ["recovery", "layout", "engine", "queue", "attach"]
    assert calls == ([] if fault=="existing" else sequence if fault is None else sequence[:sequence.index(fault)+1])
    if fault is None:
        assert application.state.recovered_engine_session is session
    elif fault!="existing":
        assert application.state.recovered_engine_session is None
        assert result["failed_stage"]==fault
