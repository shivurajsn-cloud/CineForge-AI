"""Wan 2.1 five-second presets; balanced is experimental."""
from copy import deepcopy

PRESETS = {
    "fast": (640, 368, 12),
    "balanced": (720, 416, 18),
    "quality": (832, 480, 25),
}

def apply_mode(workflow, mode):
    if mode not in PRESETS:
        raise ValueError("Unknown generation mode")
    result = deepcopy(workflow)
    width, height, steps = PRESETS[mode]
    for kind, values in (
        ("EmptyHunyuanLatentVideo", dict(width=width, height=height, length=81)),
        ("KSampler", dict(steps=steps)),
        ("CreateVideo", dict(fps=16)),
    ):
        nodes = [n for n in result.values() if n.get("class_type") == kind]
        if len(nodes) != 1 or not isinstance(nodes[0].get("inputs"), dict):
            raise ValueError("Incompatible workflow: " + kind)
        nodes[0]["inputs"].update(values)
    return result
