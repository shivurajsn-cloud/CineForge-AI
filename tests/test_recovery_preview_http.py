import json
from unittest.mock import MagicMock, patch
import pytest
import studio_recovery_launcher as launcher

FLAGS = ("real_generation_enabled", "recovery_executed", "connection_applied",
         "services_started", "automatic_startup_enabled", "automatic_restart_allowed",
         "automatic_install_allowed", "automatic_download_allowed", "overwrite_allowed")
EXTRA = ("app_ready", "identity_verified", "recovery_allowed", "execution_ready")

def report():
    return dict(read_only=True, mock_only=True, **dict.fromkeys(FLAGS, False))

def state():
    return dict(report(), **dict.fromkeys(EXTRA, False),
                status="CPU_PREVIEW_ONLY", next_action="KEEP_EXISTING_PREVIEW")

def verify(candidate):
    opener = MagicMock()
    responses = []
    for raw in (json.dumps(report()).encode(), json.dumps(candidate).encode(), b"Recovery status"):
        response = MagicMock()
        response.__enter__.return_value.status = 200
        response.__enter__.return_value.read.return_value = raw
        responses.append(response)
    opener.open.side_effect = responses
    with patch.object(launcher.urllib.request, "build_opener", return_value=opener):
        return launcher.verify_preview_http()

@pytest.mark.parametrize("status,action", [
    ("CPU_PREVIEW_ONLY", "KEEP_EXISTING_PREVIEW"),
    ("GPU_RECOVERY_REQUIRED", "VERIFY_OFFLINE_RECOVERY_PLAN"),
    ("ENGINE_IDENTITY_REVIEW", "VERIFY_EXISTING_ENGINE"),
    ("MANUAL_REVIEW_REQUIRED", "REVIEW_EVIDENCE"),
])
def test_valid_diagnostic_states(status, action):
    assert verify(dict(state(), status=status, next_action=action)) is True

@pytest.mark.parametrize("flag", FLAGS + EXTRA)
@pytest.mark.parametrize("value", [True, None, 0])
def test_unsafe_or_non_boolean_lock_rejected(flag, value):
    assert verify(dict(state(), **{flag: value})) is False

@pytest.mark.parametrize("flag", FLAGS + EXTRA)
def test_missing_lock_rejected(flag):
    candidate = state()
    del candidate[flag]
    assert verify(candidate) is False

@pytest.mark.parametrize("change", [
    {"read_only": False}, {"mock_only": False},
    {"status": "APP_READY"}, {"next_action": "START_ENGINE"},
])
def test_invalid_policy_rejected(change):
    assert verify(dict(state(), **change)) is False
