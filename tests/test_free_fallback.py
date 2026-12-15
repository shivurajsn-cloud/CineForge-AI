import free_fallback as f

def test_fallback(monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "http://127.0.0.1:8188")
    monkeypatch.delenv("CINEFORGE_FREE_RUNTIME_CONFIRMED", raising=False)
    calls = []
    monkeypatch.setattr(f, "auto_generate", lambda prompt: calls.append(prompt) or {"status": "queued"})
    assert f.fallback_generate("test")["status"] == "waiting"
    monkeypatch.setenv("CINEFORGE_FREE_RUNTIME_CONFIRMED", "1")
    monkeypatch.setattr(f, "gpu_plan", lambda: {"status": "connected", "mode": "no_supported_gpu_detected"})
    assert f.fallback_generate("test")["status"] == "waiting"
    assert not calls
    monkeypatch.setattr(f, "gpu_plan", lambda: {"status": "connected", "mode": "balanced", "free_gib": 14})
    assert f.fallback_generate("test")["status"] == "queued"
    assert calls == ["test"]
    monkeypatch.setenv("COMFYUI_URL", "https://example.com")
    assert f.fallback_generate("test")["status"] == "waiting"
    assert calls == ["test"]
