import json
import pytest
import install_wan22 as cli

def test_default_read_only(monkeypatch, capsys):
    entries = [{"filename": "test"}]
    monkeypatch.setattr(cli, "wan22_weights_plan", lambda: {"files": entries})
    def check(root, files):
        assert root == "/test"
        assert files is entries
        return {"download_started": False}
    monkeypatch.setattr(cli, "preflight", check)
    monkeypatch.setattr(cli, "install", lambda *a, **k: pytest.fail("unexpected download"))
    assert cli.main(["/test"]) == 0
    assert json.loads(capsys.readouterr().out) == {"download_started": False}

def test_explicit_download(monkeypatch, capsys):
    entries = [{"filename": "test"}]
    monkeypatch.setattr(cli, "wan22_weights_plan", lambda: {"files": entries})
    def install(root, files, *, download):
        assert root == "/test"
        assert files is entries
        assert download is True
        return {"pending_bytes": 0}
    monkeypatch.setattr(cli, "install", install)
    monkeypatch.setattr(cli, "preflight", lambda *a: pytest.fail("unexpected direct preflight"))
    assert cli.main(["/test", "--download"]) == 0
    assert json.loads(capsys.readouterr().out)["pending_bytes"] == 0

@pytest.mark.parametrize("args", [[], ["/test", "--unknown"]])
def test_invalid_arguments(monkeypatch, args):
    monkeypatch.setattr(cli, "wan22_weights_plan", lambda: pytest.fail("unexpected metadata access"))
    with pytest.raises(SystemExit) as exc:
        cli.main(args)
    assert exc.value.code == 2

def test_failure_propagates(monkeypatch):
    def fail(*a):
        raise OSError("disk failure")
    monkeypatch.setattr(cli, "preflight", fail)
    with pytest.raises(OSError, match="disk failure"):
        cli.main(["/test"])

def test_installer_metadata_failure_propagates(monkeypatch):
    def blocked(*args, **kwargs):
        raise OSError("Publisher metadata verification failed")
    monkeypatch.setattr(cli, "install", blocked)
    with pytest.raises(OSError, match="Publisher metadata verification failed"):
        cli.main(["/test", "--download"])
