import pytest
import smart_optimization as opt

@pytest.mark.parametrize("tier,free,preference,expected", [
    ("low_vram", 7, "speed", "fast"),
    ("low_vram", 7, "balanced", "fast"),
    ("low_vram", 7, "quality", "fast"),
    ("balanced", 16, "speed", "fast"),
    ("balanced", 16, "balanced", "balanced"),
    ("balanced", 16, "quality", "balanced"),
    ("high_vram", 28, "speed", "fast"),
    ("high_vram", 28, "balanced", "balanced"),
    ("high_vram", 28, "quality", "quality"),
])
def test_recommendation(monkeypatch, tier, free, preference, expected):
    monkeypatch.setattr(opt, "gpu_plan", lambda: {
        "status": "connected", "mode": tier, "free_gib": free})
    result = opt.recommend_mode(preference)
    assert result["status"] == "recommended"
    assert result["mode"] == expected
    assert (result["width"], result["height"], result["steps"]) == opt.PRESETS[expected]
    assert result["reference_t4_seconds"] == opt.REFERENCE_SECONDS[expected]
    assert result["generation_started"] is False
    assert result["memory_safety_verified"] is False
    assert result["time_is_prediction"] is False

@pytest.mark.parametrize("gpu", [
    {"status": "unreachable", "mode": "unavailable"},
    {"status": "connected", "mode": "no_supported_gpu_detected"},
    {"status": "connected", "mode": "low_vram", "free_gib": 0},
])
def test_waiting(monkeypatch, gpu):
    monkeypatch.setattr(opt, "gpu_plan", lambda: gpu)
    assert opt.recommend_mode() == {
        "status": "waiting", "mode": None, "generation_started": False}

def test_invalid_preference(monkeypatch):
    def unexpected():
        pytest.fail("Invalid preference must not probe GPU")
    monkeypatch.setattr(opt, "gpu_plan", unexpected)
    with pytest.raises(ValueError):
        opt.recommend_mode("unknown")
