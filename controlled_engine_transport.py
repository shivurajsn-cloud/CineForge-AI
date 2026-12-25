"""Explicit one-shot loopback transport; requires separately configured engine gate."""
import hashlib
import hmac
import json
import re
from threading import Lock
from urllib.request import Request, build_opener, ProxyHandler
from recovered_engine_discovery import NoRedirect

class ControlledEngineTransport:
    def __init__(self, *, secret, payload_sha256, verify_target, approved=False, require_arm=False):
        if approved is not True:
            raise PermissionError("APPROVAL_REQUIRED")
        if not isinstance(secret,str) or not re.fullmatch(r"[0-9a-f]{64}",secret):
            raise ValueError("INVALID_SECRET")
        if not isinstance(payload_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",payload_sha256):
            raise ValueError("INVALID_DIGEST")
        if not callable(verify_target):
            raise ValueError("TARGET_VERIFIER_REQUIRED")
        if type(require_arm) is not bool:
            raise ValueError("INVALID_ARM_POLICY")
        self._require_arm=require_arm
        self._secret=secret
        self._digest=payload_sha256
        self._verify_target=verify_target
        self._lock=Lock()
        self._used=False

    def __call__(self, payload):
        if not isinstance(payload,str) or len(payload)>65536:
            raise ValueError("INVALID_PAYLOAD")
        body=payload.encode("utf-8")
        if not 0<len(body)<=65536 or not hmac.compare_digest(hashlib.sha256(body).hexdigest(),self._digest):
            raise ValueError("PAYLOAD_MISMATCH")
        with self._lock:
            if self._used:
                raise PermissionError("TRANSPORT_ALREADY_USED")
            if self._verify_target() is not True:
                raise PermissionError("TARGET_REVIEW_REQUIRED")
            self._used=True
            request=Request("http://127.0.0.1:8188/prompt",data=body,method="POST",
                headers={"Authorization":"Bearer "+self._secret,"Content-Type":"application/json"})
            self._secret=None
            opener=build_opener(ProxyHandler({}),NoRedirect())
            if self._require_arm:
                arm=Request("http://127.0.0.1:8188/cineforge/arm",data=body,method="POST",
                            headers=dict(request.header_items()))
                with opener.open(arm,timeout=15) as response:
                    data=response.read(65537)
                    if response.status!=200 or len(data)>65536:
                        raise RuntimeError("ARM_NOT_CONFIRMED")
                    ack=json.loads(data)
                    if type(ack) is not dict or set(ack)!={"armed"} or ack["armed"] is not True:
                        raise RuntimeError("ARM_NOT_CONFIRMED")
                listener=getattr(self._verify_target,"listener_only",self._verify_target)
                if listener() is not True:
                    raise PermissionError("TARGET_REVIEW_REQUIRED")
            with opener.open(request,timeout=15) as response:
                data=response.read(65537)
                if response.status!=200 or len(data)>65536:
                    raise RuntimeError("UNCONFIRMED_RESPONSE")
            result=json.loads(data)
            if not isinstance(result,dict):
                raise RuntimeError("UNCONFIRMED_RESPONSE")
            return result
