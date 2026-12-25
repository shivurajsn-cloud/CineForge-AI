"""Start one isolated generation engine and execute one approved test job."""
import time
from controlled_generation_engine_launcher import launch_generation_engine
from controlled_generation_engine_identity import bind_generation_target
from controlled_generation_execution import execute_generation

def start_and_generate(layout,prompt,*,approved=False,startup_timeout_seconds=600):
    result=dict(status="APPROVAL_REQUIRED",process_spawned=False,submitted=False,
                verified=False,automatic_retry=False)
    if approved is not True:
        return result
    if type(startup_timeout_seconds) is not int or not 1<=startup_timeout_seconds<=600:
        return dict(result,status="INVALID_STARTUP_TIMEOUT")
    try:
        launch,private=launch_generation_engine(layout,prompt,approved=True)
    except Exception:
        return dict(result,status="ENGINE_STARTUP_OUTCOME_UNKNOWN",process_spawned=None)
    result.update(process_spawned=launch.get("process_spawned"),pid=launch.get("pid"),
                  log=launch.get("log"))
    if launch.get("status")!="GENERATION_ENGINE_AWAITING_VERIFICATION" or launch.get("process_spawned") is not True:
        return dict(result,status=launch.get("status","ENGINE_STARTUP_REVIEW_REQUIRED"))
    try:
        if not isinstance(private,dict):
            return dict(result,status="ENGINE_AUTHORIZATION_REVIEW_REQUIRED")
        verifier=bind_generation_target(layout,launch,approved=True)
        deadline=time.monotonic()+startup_timeout_seconds
        while time.monotonic()<deadline:
            if verifier.listener_only() is True:
                if verifier() is True:
                    if time.monotonic()>=deadline:
                        break
                    execution=execute_generation(layout,launch,private,prompt,approved=True)
                    return dict(result,**execution)
                return dict(result,status="ENGINE_IDENTITY_REVIEW_REQUIRED")
            remaining=deadline-time.monotonic()
            if remaining>0:
                time.sleep(min(2,remaining))
        return dict(result,status="ENGINE_STARTUP_TIMEOUT")
    except Exception:
        return dict(result,status="GENERATION_STARTUP_REVIEW_REQUIRED",submitted=None)
