from recovery_capacity_manager import calculate_capacity, probe_capacity
from recovery_execution_preflight import MIN_FREE_BYTES, MODELS
from unittest.mock import patch

COMPONENTS = dict(source=100, dependencies=200, app=300, temporary=400)

def test_floor_and_boundary():
    assert calculate_capacity(COMPONENTS, MIN_FREE_BYTES)["capacity_estimate_passed"] is True
    assert calculate_capacity(COMPONENTS, MIN_FREE_BYTES - 1)["capacity_estimate_passed"] is False

def test_copy_model_budget():
    payload = sum(COMPONENTS.values()) + sum(size for _, size in MODELS.values())
    required = payload + (payload + 3) // 4
    result = calculate_capacity(COMPONENTS, required, True)
    assert result["required_bytes"] == required
    assert result["capacity_estimate_passed"] is True
    assert result["target_capacity_verified"] is False
    assert result["execution_ready"] is False
    assert result["recovery_allowed"] is False

def test_invalid_evidence():
    for bad in (None, {}, dict(COMPONENTS, app=True), dict(COMPONENTS, app=-1)):
        assert calculate_capacity(bad, MIN_FREE_BYTES)["capacity_estimate_passed"] is False
    assert calculate_capacity(COMPONENTS, None)["capacity_estimate_passed"] is False
    assert calculate_capacity(COMPONENTS, MIN_FREE_BYTES, 1)["capacity_estimate_passed"] is False

def test_disk_probe_failure():
    with patch("recovery_capacity_manager.shutil.disk_usage", side_effect=OSError):
        assert probe_capacity(COMPONENTS)["capacity_estimate_passed"] is False
