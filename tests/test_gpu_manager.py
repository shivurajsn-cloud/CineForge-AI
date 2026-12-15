import pytest
import gpu_manager as g

@pytest.mark.parametrize("free,mode", [(8,"low_vram"),(14,"balanced"),(30,"high_vram")])
def test_modes(monkeypatch, free, mode):
    monkeypatch.setattr(g, "runtime_info", lambda: {"status":"connected","devices":[{"type":"cuda","name":"test","vram_free":free*g.GIB}]})
    plan = g.gpu_plan()
    assert plan["mode"] == mode
    assert plan["applied"] is False

def test_offline(monkeypatch):
    monkeypatch.setattr(g, "runtime_info", lambda: {"status":"unreachable"})
    assert g.gpu_plan()["mode"] == "unavailable"

def test_cpu(monkeypatch):
    monkeypatch.setattr(g, "runtime_info", lambda: {"status":"connected","devices":[{"type":"cpu","vram_free":0}]})
    assert g.gpu_plan()["mode"] == "no_supported_gpu_detected"
