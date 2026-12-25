"""In-process approval store. Not an engine transport or HTTP authorization."""
import hashlib
import secrets
import time
from threading import Lock
from controlled_wan22_job import prepare_test_job
from controlled_generation_readiness import check_generation_readiness

class GenerationAuthorization:
    def __init__(self):
        self._lock = Lock()
        self._grant = None

    def authorize(self, session, prompt, *, approved=False):
        result = dict(status="APPROVAL_REQUIRED", submitted=False, real_generation_enabled=False)
        if approved is not True:
            return result
        with self._lock:
            self._grant = None
            job = prepare_test_job(prompt, approved=True)
            if job.get("status") != "TEST_JOB_PREPARED":
                return dict(result, status="INVALID_JOB")
            readiness = check_generation_readiness(session, prompt, approved=True)
            if readiness.get("preliminary_ready") is not True or readiness.get("payload_sha256") != job["payload_sha256"]:
                return dict(result, status="READINESS_REQUIRED")
            token = secrets.token_urlsafe(32)
            self._grant = (token, session, job["payload_sha256"], time.monotonic()+60)
            return dict(result, status="LOCAL_APPROVAL_CREATED", token=token,
                        payload=job["payload"], payload_sha256=job["payload_sha256"], expires_in_seconds=60)

    def consume(self, session, token, payload):
        with self._lock:
            grant = self._grant
            if grant is None:
                return False
            if time.monotonic() >= grant[3]:
                self._grant = None
                return False
            if not isinstance(token, str) or not token.isascii() or not isinstance(payload, str):
                return False
            if not secrets.compare_digest(token, grant[0]) or session is not grant[1]:
                return False
            if len(payload)>65536:
                return False
            try:
                digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            except UnicodeError:
                return False
            if not secrets.compare_digest(digest, grant[2]):
                return False
            self._grant = None
            return True
