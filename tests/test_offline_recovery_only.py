import pytest
import studio_startup_plan as planner

@pytest.mark.parametrize("approved", [True, False])
@pytest.mark.parametrize("mode", [True, None, 1, "true"])
def test_offline_mode_precedence(monkeypatch, approved, mode):
    def forbidden(*args, **kwargs):
        pytest.fail("Unrelated startup or execution called")
    for name in ("recover", "discover_state", "discover_preflight",
                 "discover_recovery_plan", "discover_verified_recovery_plan",
                 "discover_startup_decision"):
        monkeypatch.setattr(planner, name, forbidden)
    calls = []
    def coordinate():
        calls.append(True)
        return planner.build_decision(None)
    monkeypatch.setattr(planner, "coordinate_recovery", coordinate)
    result = planner.startup(approved=approved, source="/unused",
        verify_archives=True, preflight_only=True, state_only=True,
        decision_only=True, offline_recovery_only=mode)
    assert len(calls) == int(mode is True)
    assert result["startup_allowed"] is False
    assert result["recovery_allowed"] is False
    assert result["real_generation_enabled"] is False
    assert result["services_started"] is False
    assert result["read_only"] is True
