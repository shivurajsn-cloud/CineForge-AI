"""Explicit submission against a separately launched generation engine."""
import json
from urllib.request import build_opener, ProxyHandler
from recovered_engine_discovery import NoRedirect
from recovered_engine_session import ReadOnlyEngineSession
from controlled_generation_engine_identity import bind_generation_target
from controlled_generation_authorization import GenerationAuthorization
from controlled_submission import submit_approved_job
from controlled_engine_transport import ControlledEngineTransport
from controlled_wan22_job import prepare_test_job

class GenerationReadSession(ReadOnlyEngineSession):
    def __init__(self, verifier):
        self._verifier=verifier
        self._listener_verifier=getattr(verifier,"listener_only",verifier)
        if self._verifier() is not True:
            raise RuntimeError("ENGINE_REVIEW_REQUIRED")

    def query(self, endpoint):
        if endpoint not in ("/system_stats","/object_info","/queue"):
            raise PermissionError("ENGINE_ACCESS_LOCKED")
        if self._listener_verifier() is not True:
            raise RuntimeError("ENGINE_REVIEW_REQUIRED")
        opener=build_opener(ProxyHandler({}),NoRedirect())
        with opener.open("http://127.0.0.1:8188"+endpoint,timeout=10) as response:
            data=response.read(32*1024**2+1)
            if response.status!=200 or len(data)>32*1024**2:
                raise RuntimeError("INVALID_ENGINE_RESPONSE")
        payload=json.loads(data)
        if not isinstance(payload,dict) or self._listener_verifier() is not True:
            raise RuntimeError("ENGINE_REVIEW_REQUIRED")
        return payload

def submit_generation_session(layout, launch, private, prompt, *, approved=False):
    result=dict(status="APPROVAL_REQUIRED",submitted=False,automatic_retry=False,
                real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        job=prepare_test_job(prompt,approved=True)
        if job.get("status")!="TEST_JOB_PREPARED" or private.get("payload_sha256")!=job["payload_sha256"]:
            raise ValueError("PAYLOAD_MISMATCH")
        verifier=bind_generation_target(layout,launch,approved=True)
        session=GenerationReadSession(verifier)
        authorization=GenerationAuthorization()
        grant=authorization.authorize(session,prompt,approved=True)
        if grant.get("status")!="LOCAL_APPROVAL_CREATED" or grant.get("payload")!=job["payload"]:
            return dict(result,status="GENERATION_AUTHORIZATION_REVIEW_REQUIRED")
        transport=ControlledEngineTransport(secret=private["secret"],payload_sha256=job["payload_sha256"],
                                           verify_target=verifier,approved=True,require_arm=True)
    except Exception:
        return dict(result,status="GENERATION_SESSION_REVIEW_REQUIRED")
    return submit_approved_job(session,authorization,grant,transport,approved=True)
