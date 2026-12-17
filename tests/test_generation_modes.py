import pytest
from generation_modes import apply_mode
from generation_queue import load_workflow

@pytest.mark.parametrize("mode,width,height,steps", [
    ("fast", 640, 368, 12),
    ("balanced", 720, 416, 18),
    ("quality", 832, 480, 25),
])
def test_presets(mode, width, height, steps):
    original = load_workflow("wan-2.1")
    result = apply_mode(original, mode)
    nodes = {n["class_type"]: n["inputs"] for n in result.values()}
    assert nodes["EmptyHunyuanLatentVideo"]["width"] == width
    assert nodes["EmptyHunyuanLatentVideo"]["height"] == height
    assert nodes["EmptyHunyuanLatentVideo"]["length"] == 81
    assert nodes["KSampler"]["steps"] == steps
    assert nodes["CreateVideo"]["fps"] == 16
    assert original != result

def test_invalid_mode():
    with pytest.raises(ValueError):
        apply_mode({}, "unknown")

def test_incompatible_workflow():
    with pytest.raises(ValueError):
        apply_mode({}, "fast")
