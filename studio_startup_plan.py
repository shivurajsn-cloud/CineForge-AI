"""One-click preview orchestration; recovery remains planning only."""
from automatic_recovery_planner import discover_recovery_plan, discover_verified_recovery_plan
from studio_recovery_launcher import recover
from recovery_execution_preflight import discover_preflight


from automatic_recovery_state_manager import discover_state
from unified_startup_decision_manager import discover_startup_decision, build_decision
from offline_recovery_coordinator import coordinate_recovery


def startup(approved=False, source=None, verify_archives=False, preflight_only=False, state_only=False, decision_only=False, offline_recovery_only=False):
    if offline_recovery_only is not False:
        return coordinate_recovery() if offline_recovery_only is True else build_decision(None)
    if decision_only is not False:
        return discover_startup_decision() if decision_only is True else build_decision(None)
    if state_only is not False:
        state = discover_state() if state_only is True else None
        return dict(status="STATE_ONLY" if state is not None else "STATE_REVIEW_REQUIRED",
                    recovery_state=state, preview_ready=False, read_only=True,
                    mock_only=True, recovery_allowed=False, recovery_executed=False,
                    execution_ready=False, services_started=False,
                    real_generation_enabled=False, automatic_startup_enabled=False,
                    automatic_download_allowed=False, automatic_install_allowed=False,
                    automatic_restart_allowed=False, overwrite_allowed=False)
    if preflight_only is not False:
        report = discover_preflight() if preflight_only is True else None
        return dict(status="PREFLIGHT_ONLY" if report is not None else "PREFLIGHT_REVIEW_REQUIRED",
                    preflight=report, preview_ready=False, recovery_allowed=False,
                    real_generation_enabled=False, automatic_download_allowed=False,
                    automatic_install_allowed=False, automatic_restart_allowed=False,
                    overwrite_allowed=False, services_started=False)
    # Never invoke the existing launcher without explicit approval and local source.
    plan = (discover_verified_recovery_plan() if verify_archives is True
            else discover_recovery_plan())
    result = dict(recovery_plan=plan, preview_ready=False,
                  status="APPROVAL_REQUIRED", real_generation_enabled=False,
                  automatic_download_allowed=False, automatic_install_allowed=False,
                  automatic_restart_allowed=False, overwrite_allowed=False)
    if approved is not True:
        return result
    if source is None:
        return dict(result, status="LOCAL_SOURCE_REQUIRED")
    try:
        preview = recover(approved=True, source=source)
    except Exception:
        return dict(result, status="PREVIEW_REVIEW_REQUIRED")
    if not isinstance(preview, dict):
        return dict(result, status="PREVIEW_REVIEW_REQUIRED")
    if not all(preview.get(k) is False for k in (
            "real_generation_enabled", "engine_started", "automatic_install_allowed",
            "automatic_download_allowed", "overwrite_allowed", "restart_allowed")):
        return dict(result, status="PREVIEW_REVIEW_REQUIRED")
    ready = preview.get("preview_ready") is True and preview.get("status") == "PREVIEW_READY"
    return dict(result, status="PREVIEW_READY" if ready else "PREVIEW_REVIEW_REQUIRED",
                preview_ready=ready, preview=preview)


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("--approve-preview", action="store_true")
    parser.add_argument("--source")
    parser.add_argument("--verify-archives", action="store_true")
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--state-only", action="store_true")
    parser.add_argument("--decision-only", action="store_true")
    parser.add_argument("--offline-recovery-only", action="store_true")
    args = parser.parse_args()
    print(json.dumps(startup(args.approve_preview, args.source, args.verify_archives, args.preflight_only, args.state_only, args.decision_only, args.offline_recovery_only)))
