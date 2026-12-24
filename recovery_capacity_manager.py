"""Read-only preliminary recovery capacity budgeting, not execution approval."""
import shutil
from recovery_execution_preflight import MODELS, MIN_FREE_BYTES

def calculate_capacity(component_bytes, free_bytes, copy_models=False):
    required_keys = ("source", "dependencies", "app", "temporary")
    result = dict(status="CAPACITY_REVIEW_REQUIRED", required_bytes=None,
                  free_bytes=free_bytes, capacity_estimate_passed=False,
                  read_only=True, recovery_allowed=False, execution_ready=False,
                  real_generation_enabled=False)
    if (not isinstance(component_bytes, dict)
            or type(copy_models) is not bool
            or type(free_bytes) is not int or free_bytes < 0
            or any(type(component_bytes.get(k)) is not int
                   or component_bytes[k] <= 0 for k in required_keys)):
        return result
    payload = sum(component_bytes[k] for k in required_keys)
    if copy_models:
        payload += sum(size for _, size in MODELS.values())
    # Reserve 25 percent overhead plus a minimum 10 GiB free-space floor.
    required = max(MIN_FREE_BYTES, payload + (payload + 3) // 4)
    passed = free_bytes >= required
    return dict(result, required_bytes=required, capacity_estimate_passed=passed,
                status="PRELIMINARY_CAPACITY_PASS" if passed else "INSUFFICIENT_CAPACITY",
                evidence_source="caller_estimates", target_capacity_verified=False)

def probe_capacity(component_bytes, workspace="/content", copy_models=False):
    try:
        free = shutil.disk_usage(workspace).free
    except (OSError, ValueError, TypeError):
        free = None
    return calculate_capacity(component_bytes, free, copy_models)
