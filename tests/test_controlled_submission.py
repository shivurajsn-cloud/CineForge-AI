import pytest
from controlled_submission import submit_approved_job
import controlled_generation_authorization as auth
from controlled_wan22_job import prepare_test_job
from recovered_engine_session import ReadOnlyEngineSession

JOB_ID = "12345678-1234-4234-8234-123456789abc"

@pytest.mark.parametrize("fault", [None, "approval", "session", "grant", "transport", "queue", "token", "exception", "response", "job_id"])
def test_submission(monkeypatch, fault):
    session = ReadOnlyEngineSession({}, {})
    monkeypatch.setattr(session, "query", lambda endpoint: {"queue_running":[1] if fault=="queue" else [], "queue_pending":[]})
    monkeypatch.setattr(auth, "check_generation_readiness", lambda session,prompt,**kw:
        dict(preliminary_ready=True,payload_sha256=prepare_test_job(prompt,approved=True)["payload_sha256"]))
    store = auth.GenerationAuthorization()
    grant = store.authorize(session,"test",approved=True)
    calls = []
    def transport(payload):
        calls.append(payload)
        if fault=="exception":
            raise TimeoutError()
        return dict(prompt_id="bad" if fault=="job_id" else JOB_ID,
                    node_errors={"bad":1} if fault=="response" else {})
    if fault=="token":
        grant["token"]="wrong"
    result = submit_approved_job(None if fault=="session" else session, store,
        {} if fault=="grant" else grant, None if fault=="transport" else transport,
        approved=fault!="approval")
    assert result["automatic_retry"] is False
    assert result["real_generation_enabled"] is False
    if fault is None:
        assert result["submitted"] is True
        assert result["prompt_id"] == JOB_ID
    elif fault in ("exception","response","job_id"):
        assert result["submitted"] is None
        assert result["status"]=="SUBMISSION_OUTCOME_UNKNOWN"
    else:
        assert result["submitted"] is False
    if fault is None or fault in ("exception","response","job_id"):
        assert len(calls)==1
        repeat=submit_approved_job(session,store,grant,transport,approved=True)
        assert repeat["status"]=="AUTHORIZATION_REJECTED"
        assert len(calls)==1
    else:
        assert calls==[]
