import pytest
from recovered_gpu_capacity import review_gpu_capacity, MIN_TOTAL_BYTES, MIN_FREE_BYTES

@pytest.mark.parametrize("evidence", [None, {}, {"gpu_available": False},
    {"gpu_available": 1}, {"gpu_available": True, "total_bytes": True, "free_bytes": 0},
    {"gpu_available": True, "total_bytes": 10, "free_bytes": 11},
    {"gpu_available": True, "total_bytes": 10, "free_bytes": -1}])
def test_invalid(evidence):
    result = review_gpu_capacity(evidence)
    assert result["status"] == "GPU_CAPACITY_REVIEW_REQUIRED"
    assert result["capacity_verified"] is False
    assert result["real_generation_enabled"] is False

@pytest.mark.parametrize("total,free,expected", [
    (MIN_TOTAL_BYTES, MIN_FREE_BYTES, "GPU_CAPACITY_EVIDENCE_ACCEPTED"),
    (MIN_TOTAL_BYTES-1, MIN_FREE_BYTES, "INSUFFICIENT_GPU_CAPACITY"),
    (MIN_TOTAL_BYTES, MIN_FREE_BYTES-1, "INSUFFICIENT_GPU_CAPACITY")])
def test_thresholds(total, free, expected):
    result = review_gpu_capacity(dict(gpu_available=True,total_bytes=total,free_bytes=free))
    assert result["status"] == expected
    assert result["capacity_verified"] is False
    assert result["production_recovery_allowed"] is False
    assert result["services_started"] is False
    assert result["real_generation_enabled"] is False
