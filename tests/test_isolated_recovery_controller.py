import pytest
import isolated_recovery_controller as controller

STAGES = [
    ("source", "restore_isolated_source", "ISOLATED_SOURCE_RESTORED", "source_restored"),
    ("dependencies", "restore_isolated_dependencies", "ISOLATED_DEPENDENCIES_RESTORED", "dependencies_restored"),
    ("models", "link_isolated_models", "ISOLATED_MODELS_LINKED", "models_linked"),
]

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_unapproved(monkeypatch, approval):
    def forbidden(**kwargs):
        pytest.fail("Unexpected execution")
    for _, method, _, _ in STAGES:
        monkeypatch.setattr(controller, method, forbidden)
    assert controller.recover_isolated_components(approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("failure", [None, "source", "dependencies", "models"])
def test_sequence(monkeypatch, failure):
    calls = []
    def make(name, status, flag):
        def execute(*, approved=False):
            assert approved is True
            calls.append(name)
            return dict(status="FAILED" if name == failure else status,
                        **{flag: True}, destination="/sandbox/" + name,
                        sandbox_only=True, production_recovery_allowed=False,
                        overwrite_allowed=False, services_started=False,
                        real_generation_enabled=False)
        return execute
    for name, method, status, flag in STAGES:
        monkeypatch.setattr(controller, method, make(name, status, flag))
    result = controller.recover_isolated_components(approved=True)
    names = [s[0] for s in STAGES]
    if failure:
        assert result["status"] == "COMPONENT_REVIEW_REQUIRED"
        assert result["failed_stage"] == failure
        assert calls == names[:names.index(failure)+1]
    else:
        assert result["status"] == "ISOLATED_COMPONENTS_RESTORED"
        assert calls == names
    assert result["runtime_compatible"] is False
    assert result["production_recovery_allowed"] is False
    assert result["real_generation_enabled"] is False
