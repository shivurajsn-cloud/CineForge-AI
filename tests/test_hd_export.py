import subprocess
from unittest.mock import Mock
import pytest
import hd_export

def test_export_command(tmp_path, monkeypatch):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"mock")
    destination = tmp_path / "hd.mp4"
    run = Mock()
    monkeypatch.setattr(hd_export.subprocess, "run", run)
    result = hd_export.export_hd(source, destination)
    command = run.call_args.args[0]
    assert command[0] == "ffmpeg"
    assert "-n" in command
    assert "0:a:0?" in command
    assert "libx264" in command
    assert "yuv420p" in command
    assert "scale=1280:720" in command[command.index("-vf") + 1]
    assert "force_original_aspect_ratio=decrease" in command[command.index("-vf") + 1]
    assert "pad=1280:720" in command[command.index("-vf") + 1]
    assert run.call_args.kwargs == {"check": True, "timeout": 600}
    assert result["native_hd"] is False
    assert result["ai_upscaled"] is False
    assert (result["width"], result["height"]) == (1280, 720)

@pytest.mark.parametrize("case", ["missing", "same", "extension", "exists"])
def test_invalid_paths(tmp_path, monkeypatch, case):
    source = tmp_path / "source.mp4"
    destination = tmp_path / "hd.mp4"
    if case != "missing":
        source.write_bytes(b"mock")
    if case == "same":
        destination = source
    elif case == "extension":
        destination = tmp_path / "hd.avi"
    elif case == "exists":
        destination.write_bytes(b"keep")
    run = Mock()
    monkeypatch.setattr(hd_export.subprocess, "run", run)
    with pytest.raises((ValueError, FileExistsError)):
        hd_export.export_hd(source, destination)
    run.assert_not_called()
    if case == "exists":
        assert destination.read_bytes() == b"keep"

@pytest.mark.parametrize("error", [subprocess.CalledProcessError(1, "ffmpeg"), subprocess.TimeoutExpired("ffmpeg", 600), FileNotFoundError("ffmpeg")])
def test_export_failure(tmp_path, monkeypatch, error):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"mock")
    monkeypatch.setattr(hd_export.subprocess, "run", Mock(side_effect=error))
    with pytest.raises(type(error)):
        hd_export.export_hd(source, tmp_path / "hd.mp4")
