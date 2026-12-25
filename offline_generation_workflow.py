"""Explicitly approved isolated recovery and single test generation."""
from runtime_compatibility_manager import plan_recovery
from controlled_wan22_job import prepare_test_job
from isolated_recovery_controller import recover_isolated_components
from recovered_component_layout import assemble_recovered_layout
from controlled_generation_startup import start_and_generate

def run_offline_generation(prompt, *, approved=False):
    result=dict(status="APPROVAL_REQUIRED",sandbox_only=True,
                production_recovery_allowed=False,overwrite_allowed=False,
                process_spawned=False,submitted=False,verified=False,automatic_retry=False)
    if approved is not True:
        return result
    stage="prompt"
    try:
        job=prepare_test_job(prompt,approved=True)
        if job.get("status")!="TEST_JOB_PREPARED":
            return dict(result,status="TEST_JOB_REVIEW_REQUIRED",failed_stage=stage)
        stage="runtime"
        runtime=plan_recovery()
        if runtime.get("status")!="RECOVERY_PREFLIGHT_REQUIRED" or runtime.get("runtime_compatible") is not True:
            return dict(result,status=runtime.get("status","RUNTIME_REVIEW_REQUIRED"),failed_stage=stage)
        stage="recovery"
        recovery=recover_isolated_components(approved=True)
        if recovery.get("status")!="ISOLATED_COMPONENTS_RESTORED":
            return dict(result,status="OFFLINE_RECOVERY_REVIEW_REQUIRED",failed_stage=stage,
                        recovery=recovery)
        stage="layout"
        layout=assemble_recovered_layout(recovery,approved=True)
        if layout.get("status")!="LAYOUT_REVIEW_REQUIRED" or layout.get("layout_ready") is not True:
            return dict(result,status="COMPONENT_PATH_REVIEW_REQUIRED",failed_stage=stage,
                        recovery=recovery)
        stage="generation"
        execution=start_and_generate(layout,prompt,approved=True)
        return dict(result,**execution,recovery=recovery,layout=layout)
    except Exception:
        if stage=="generation":
            result.update(process_spawned=None,submitted=None)
        return dict(result,status="OFFLINE_GENERATION_REVIEW_REQUIRED",failed_stage=stage)
