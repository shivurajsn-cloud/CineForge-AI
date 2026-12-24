"""Validate GPU capacity evidence without loading models or starting services."""
MIN_TOTAL_BYTES = 14 * 1024**3
MIN_FREE_BYTES = 4 * 1024**3

def review_gpu_capacity(evidence):
    result = dict(status="GPU_CAPACITY_REVIEW_REQUIRED", capacity_verified=False,
                  production_recovery_allowed=False, services_started=False,
                  real_generation_enabled=False)
    if not isinstance(evidence, dict) or evidence.get("gpu_available") is not True:
        return result
    total = evidence.get("total_bytes")
    free = evidence.get("free_bytes")
    if type(total) is not int or type(free) is not int or not 0 <= free <= total:
        return result
    if total < MIN_TOTAL_BYTES or free < MIN_FREE_BYTES:
        return dict(result, status="INSUFFICIENT_GPU_CAPACITY")
    return dict(result, status="GPU_CAPACITY_EVIDENCE_ACCEPTED",
                capacity_verified=False, preliminary_capacity_passed=True,
                total_bytes=total, free_bytes=free)
