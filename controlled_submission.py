"""Local submission controller. Requires a separately verified engine-side transport."""
import json
import uuid
from controlled_generation_authorization import GenerationAuthorization
from recovered_engine_session import ReadOnlyEngineSession

def submit_approved_job(session, authorization, grant, transport, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", submitted=False, automatic_retry=False,
                  real_generation_enabled=False)
    if approved is not True:
        return result
    if not isinstance(session, ReadOnlyEngineSession) or not isinstance(authorization, GenerationAuthorization):
        return dict(result, status="SESSION_REVIEW_REQUIRED")
    if not isinstance(grant, dict) or grant.get("status") != "LOCAL_APPROVAL_CREATED":
        return dict(result, status="INVALID_GRANT")
    if not callable(transport):
        return dict(result, status="TRANSPORT_REQUIRED")
    try:
        queue = session.query("/queue")
        if queue.get("queue_running") != [] or queue.get("queue_pending") != []:
            return dict(result, status="QUEUE_REVIEW_REQUIRED")
        payload = grant.get("payload")
        if not authorization.consume(session, grant.get("token"), payload):
            return dict(result, status="AUTHORIZATION_REJECTED")
    except Exception:
        return dict(result, status="SUBMISSION_PREFLIGHT_REQUIRED")
    # A transport exception can occur after the server accepted the job.
    # Never retry automatically or report definite rejection in that case.
    try:
        response = transport(payload)
        if not isinstance(response, dict) or response.get("node_errors") != {}:
            raise ValueError("UNCONFIRMED_RESPONSE")
        job_id = response.get("prompt_id")
        if not isinstance(job_id, str) or str(uuid.UUID(job_id)) != job_id:
            raise ValueError("INVALID_JOB_ID")
        return dict(result, status="SUBMISSION_ACKNOWLEDGED", submitted=True, prompt_id=job_id)
    except Exception:
        return dict(result, status="SUBMISSION_OUTCOME_UNKNOWN", submitted=None)
