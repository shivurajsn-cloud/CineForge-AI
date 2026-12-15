import pytest
from launch_comfy import build_command

@pytest.mark.parametrize("mode,flag",[("low_vram","--lowvram"),("balanced","--normalvram"),("high_vram","--highvram")])
def test_modes(tmp_path,mode,flag):
    (tmp_path / "main.py").touch()
    command = build_command(tmp_path,mode)
    assert command[-1] == flag
    assert command[command.index("--listen")+1] == "127.0.0.1"

def test_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_command(tmp_path,"low_vram")

def test_invalid(tmp_path):
    (tmp_path / "main.py").touch()
    with pytest.raises(ValueError):
        build_command(tmp_path,"invalid")
