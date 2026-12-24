import pytest
import studio_startup_plan as planner

@pytest.mark.parametrize("approved", [False, True])
@pytest.mark.parametrize("mode", [True, None, 1, "true"])
def test_decision_only_never_executes(monkeypatch, approved, mode):
    def forbidden(*args, **kwargs):
        pytest.fail("Execution or unrelated discovery invoked")
    for name in ("recover", "discover_recovery_plan", "discover_verified_recovery_plan",
                 "discover_preflight", "discover_state"):
        monkeypatch.setattr(planner, name, forbidden)
    calls = []
    def discover():
        calls.append(True)
        return planner.build_decision(None)
    monkeypatch.setattr(planner, "discover_startup_decision", discover)
    result = planner.startup(approved=approved, source="/unused",
                             verify_archives=True, preflight_only=True,
                             state_only=True, decision_only=mode)
    assert len(calls) == int(mode is True)
    assert result["startup_allowed"] is False
    assert result["real_generation_enabled"] is False
    assert result["services_started"] is False
    assert result["read_only"] is True
