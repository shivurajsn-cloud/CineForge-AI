"""Execute approved isolated recovery stages in order; never start services."""
from isolated_source_executor import restore_isolated_source
from isolated_dependency_executor import restore_isolated_dependencies
from isolated_model_executor import link_isolated_models

def recover_isolated_components(*, approved=False):
    result = dict(status="APPROVAL_REQUIRED", components={},
                  sandbox_only=True, runtime_compatible=False,
                  production_recovery_allowed=False, overwrite_allowed=False,
                  services_started=False, real_generation_enabled=False)
    if approved is not True:
        return result
    stages = (
        ("source", restore_isolated_source, "ISOLATED_SOURCE_RESTORED", "source_restored"),
        ("dependencies", restore_isolated_dependencies, "ISOLATED_DEPENDENCIES_RESTORED", "dependencies_restored"),
        ("models", link_isolated_models, "ISOLATED_MODELS_LINKED", "models_linked"),
    )
    for name, execute, expected, flag in stages:
        try:
            report = execute(approved=True)
            if not isinstance(report, dict):
                raise ValueError("INVALID_REPORT")
            result["components"][name] = report
            if not (report.get("status") == expected
                    and report.get(flag) is True
                    and report.get("sandbox_only") is True
                    and all(report.get(key) is False for key in (
                        "production_recovery_allowed", "overwrite_allowed",
                        "services_started", "real_generation_enabled"))
                    and isinstance(report.get("destination"), str)
                    and report["destination"]):
                return dict(result, status="COMPONENT_REVIEW_REQUIRED", failed_stage=name)
        except Exception:
            return dict(result, status="COMPONENT_REVIEW_REQUIRED", failed_stage=name)
    return dict(result, status="ISOLATED_COMPONENTS_RESTORED",
                next_action="VERIFY_RUNTIME_AND_COMPONENT_PATHS")
