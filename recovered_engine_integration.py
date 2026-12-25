"""Explicit operator workflow for isolated recovery and read-only engine attachment."""
from isolated_recovery_controller import recover_isolated_components
from recovered_component_layout import assemble_recovered_layout
from recovered_engine_session import open_engine_session

def integrate_recovered_engine(application, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", connection_applied=False,
                  production_recovery_allowed=False, real_generation_enabled=False)
    if approved is not True:
        return result
    stage = "application"
    try:
        from app import attach_recovered_engine_session
        if getattr(application.state, "recovered_engine_session", None) is not None:
            return dict(result, status="EXISTING_SESSION_REVIEW_REQUIRED")
        stage = "recovery"
        recovery = recover_isolated_components(approved=True)
        if recovery.get("status") != "ISOLATED_COMPONENTS_RESTORED":
            return dict(result, status="INTEGRATION_REVIEW_REQUIRED", failed_stage=stage, recovery=recovery)
        stage = "layout"
        layout = assemble_recovered_layout(recovery, approved=True)
        if layout.get("status") != "LAYOUT_REVIEW_REQUIRED" or layout.get("layout_ready") is not True:
            return dict(result, status="INTEGRATION_REVIEW_REQUIRED", failed_stage=stage, layout=layout)
        stage = "engine"
        evidence, session = open_engine_session(layout, approved=True)
        if evidence.get("status") != "READ_ONLY_SESSION_READY" or evidence.get("connection_applied") is not True or session is None:
            return dict(result, status="INTEGRATION_REVIEW_REQUIRED", failed_stage=stage, engine=evidence)
        stage = "queue"
        queue = session.query("/queue")
        if queue.get("queue_running") != [] or queue.get("queue_pending") != []:
            return dict(result, status="INTEGRATION_REVIEW_REQUIRED", failed_stage=stage, engine=evidence)
        stage = "attach"
        attach_recovered_engine_session(application, session)
        return dict(result, status="ISOLATED_ENGINE_SESSION_ATTACHED",
                    connection_applied=True, layout=layout, engine=evidence)
    except Exception:
        return dict(result, status="INTEGRATION_REVIEW_REQUIRED", failed_stage=stage)
