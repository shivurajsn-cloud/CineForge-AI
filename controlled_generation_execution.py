"""Execute one approved test job against an already launched generation engine."""
import time
from controlled_generation_session import submit_generation_session
from controlled_generation_engine_identity import bind_generation_target
from controlled_generation_history import GenerationHistory
from controlled_generation_output import verify_generation_output

def execute_generation(layout, launch, private, prompt, *, approved=False, timeout_seconds=1800):
    result=dict(status="APPROVAL_REQUIRED",submitted=False,verified=False,automatic_retry=False)
    if approved is not True:
        return result
    if type(timeout_seconds) is not int or not 1<=timeout_seconds<=3500:
        return dict(result,status="INVALID_POLL_TIMEOUT")
    try:
        verifier=bind_generation_target(layout,launch,approved=True)
        listener=verifier.listener_only
        if listener() is not True:
            return dict(result,status="ENGINE_REVIEW_REQUIRED")
    except Exception:
        return dict(result,status="ENGINE_REVIEW_REQUIRED")
    try:
        submission=submit_generation_session(layout,launch,private,prompt,approved=True)
    except Exception:
        return dict(result,status="SUBMISSION_OUTCOME_UNKNOWN",submitted=None)
    if submission.get("status")!="SUBMISSION_ACKNOWLEDGED" or submission.get("submitted") is not True:
        return dict(result,status=submission.get("status","SUBMISSION_REVIEW_REQUIRED"),
                    submitted=submission.get("submitted"))
    result.update(submitted=True,prompt_id=submission["prompt_id"])
    try:
        history=GenerationHistory(submission,secret=private["secret"],verify_target=listener,approved=True)
        deadline=time.monotonic()+timeout_seconds
        while time.monotonic()<deadline:
            state=history.status()
            status=state.get("status")
            if status=="GENERATION_COMPLETED":
                if listener() is not True:
                    return dict(result,status="ENGINE_REVIEW_REQUIRED")
                output=verify_generation_output(layout,state,approved=True)
                if output.get("verified") is True and listener() is True:
                    return dict(result,**output)
                return dict(result,status="VIDEO_OUTPUT_REVIEW_REQUIRED")
            if status!="GENERATION_PENDING_OR_RUNNING":
                return dict(result,status=status or "GENERATION_HISTORY_REVIEW_REQUIRED")
            remaining=deadline-time.monotonic()
            if remaining>0:
                time.sleep(min(5,remaining))
        return dict(result,status="GENERATION_POLL_TIMEOUT")
    except Exception:
        return dict(result,status="GENERATION_HISTORY_REVIEW_REQUIRED")
