import pytest
from launch_comfy import build_command

def test_precision(tmp_path):
    (tmp_path / "main.py").touch()
    assert "--fp8_e4m3fn-unet" not in build_command(tmp_path,"low_vram")
    assert "--fp8_e4m3fn-unet" in build_command(tmp_path,"low_vram","fp8_e4m3fn")
    with pytest.raises(ValueError):
        build_command(tmp_path,"low_vram","unknown")
