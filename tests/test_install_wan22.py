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
    monkeypatch.setattr(cli, "verify", lambda: {"status": "supplied_metadata_matches", "source_authenticated": True})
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

@pytest.mark.parametrize("evidence", [{"status": "metadata_unavailable"}, {"status": "metadata_mismatch", "source_authenticated": True}, {"status": "supplied_metadata_matches", "source_authenticated": False}])
def test_metadata_gate_blocks(monkeypatch, capsys, evidence):
    monkeypatch.setattr(cli, "verify", lambda: evidence)
    monkeypatch.setattr(cli, "install", lambda *a, **k: pytest.fail("unexpected download"))
    assert cli.main(["/test", "--download"]) == 1
    assert json.loads(capsys.readouterr().out)["download_started"] is False
