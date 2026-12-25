"""Read status of one acknowledged generation; never submit or retry generation."""
import json
import re
import uuid
from urllib.request import Request, build_opener, ProxyHandler
from recovered_engine_discovery import NoRedirect

class GenerationHistory:
    def __init__(self, submission, *, secret, verify_target, approved=False):
        if approved is not True:
            raise PermissionError("APPROVAL_REQUIRED")
        if submission.get("status")!="SUBMISSION_ACKNOWLEDGED" or submission.get("submitted") is not True:
            raise ValueError("ACKNOWLEDGED_JOB_REQUIRED")
        job=submission.get("prompt_id")
        if type(job) is not str or str(uuid.UUID(job))!=job:
            raise ValueError("INVALID_JOB_ID")
        if not isinstance(secret,str) or not re.fullmatch(r"[0-9a-f]{64}",secret):
            raise ValueError("INVALID_SECRET")
        if not callable(verify_target):
            raise ValueError("TARGET_VERIFIER_REQUIRED")
        self._job=job
        self._secret=secret
        self._verify=verify_target

    def status(self):
        result=dict(status="GENERATION_HISTORY_REVIEW_REQUIRED",prompt_id=self._job,
                    completed=False,automatic_retry=False)
        try:
            if self._verify() is not True:
                return result
            request=Request("http://127.0.0.1:8188/history/"+self._job,method="GET",
                            headers={"Authorization":"Bearer "+self._secret})
            opener=build_opener(ProxyHandler({}),NoRedirect())
            with opener.open(request,timeout=10) as response:
                data=response.read(4*1024**2+1)
                if response.status!=200 or len(data)>4*1024**2:
                    return result
            payload=json.loads(data)
            if self._verify() is not True or not isinstance(payload,dict):
                return result
            if not payload:
                return dict(result,status="GENERATION_PENDING_OR_RUNNING")
            if set(payload)!={self._job} or not isinstance(payload[self._job],dict):
                return result
            entry=payload[self._job]
            state=entry.get("status")
            if not isinstance(state,dict):
                return result
            if state.get("status_str")=="error":
                return dict(result,status="GENERATION_FAILED")
            if state.get("status_str")=="success" and state.get("completed") is True:
                outputs=entry.get("outputs")
                if isinstance(outputs,dict):
                    return dict(result,status="GENERATION_COMPLETED",completed=True,outputs=outputs)
            return result
        except Exception:
            return result
