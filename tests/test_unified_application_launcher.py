import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import unified_application_launcher as launcher

@pytest.fixture
def studio(monkeypatch, tmp_path):
    root = str(tmp_path.resolve())
    process = Mock()
    process.create_time.return_value = 123.0
    process.is_running.return_value = True
    process.cwd.return_value = root
    process.exe.return_value = sys.executable
    process.cmdline.return_value = [sys.executable, "-B", "-c", launcher.COMMAND]
    process.environ.return_value = {
        "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1", "CINEFORGE_REFERENCE_UPLOAD_ENABLED": "0",
        "COMFYUI_URL": "http://127.0.0.1:8188"
    }
    monkeypatch.setitem(sys.modules, "psutil", SimpleNamespace(Process=Mock(return_value=process)))
    listener = SimpleNamespace(status="LISTEN", laddr=SimpleNamespace(ip="127.0.0.1", port=7866))
    monkeypatch.setattr(launcher, "process_listeners", lambda p: [listener])
    monkeypatch.setattr(launcher.subprocess, "check_output",
                        lambda args, **kw: launcher.REVISION if args[-1] == "HEAD" else "")
    backend = dict.fromkeys(("real_generation_enabled", "recovery_executed", "connection_applied",
        "services_started", "automatic_startup_enabled", "automatic_restart_allowed",
        "automatic_install_allowed", "automatic_download_allowed", "overwrite_allowed"), False)
    backend.update(read_only=True, mock_only=True)
    state = dict(backend, status="CPU_PREVIEW_ONLY", next_action="KEEP_EXISTING_PREVIEW",
                 app_ready=False, identity_verified=False, recovery_allowed=False, execution_ready=False)
    opener = Mock()
    def open_url(url, **kw):
        response = Mock()
        response.status = 200
        response.read.return_value = (b"Recovery status" if url.endswith("/studio") else
            json.dumps(backend if url.endswith("/backend/status") else state).encode())
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        return response
    opener.open.side_effect = open_url
    monkeypatch.setattr(launcher.urllib.request, "build_opener", lambda *a: opener)
    return root, process, listener, backend, state, opener

def test_reuse(studio):
    root, *_ = studio
    result = launcher.reuse_cpu_studio(42, root, approved=True)
    assert result["status"] == "CPU_PREVIEW_REUSED"
    assert result["preview_ready"] is True
    assert result["process_started"] is False
    assert result["generation_started"] is False

@pytest.mark.parametrize("approval", [False, 1, None, "yes"])
def test_approval(studio, approval):
    root, _, _, _, _, opener = studio
    assert launcher.reuse_cpu_studio(42, root, approved=approval)["status"] == "APPROVAL_REQUIRED"
    opener.open.assert_not_called()

@pytest.mark.parametrize("flag", ["app_ready", "identity_verified", "recovery_allowed", "execution_ready",
                                  "automatic_restart_allowed", "real_generation_enabled"])
def test_unsafe_state(studio, flag):
    root, _, _, _, state, _ = studio
    state[flag] = True
    assert launcher.reuse_cpu_studio(42, root, approved=True)["preview_ready"] is False

def test_wrong_command(studio):
    root, process, *_ = studio
    process.cmdline.return_value = [sys.executable, "-B", "-c", "wrong"]
    assert launcher.reuse_cpu_studio(42, root, approved=True)["preview_ready"] is False

def test_wrong_listener(studio):
    root, _, listener, *_ = studio
    listener.laddr.ip = "0.0.0.0"
    assert launcher.reuse_cpu_studio(42, root, approved=True)["preview_ready"] is False

def test_gpu_without_approval(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["launcher", "--mode", "gpu", "--prompt", "test"])
    assert launcher.main() == 1

def test_legacy_psutil():
    from studio_recovery_launcher import process_listeners
    old = SimpleNamespace(connections=Mock(return_value=[]))
    assert process_listeners(old) == []
    old.connections.assert_called_once_with(kind="tcp")
