import app as a

def test_generation_lock(monkeypatch):
    def submit(model, prompt):
        assert a.engine_request_lock.locked()
        return {"status": "queued"}
    monkeypatch.setattr(a, "fallback_plan", lambda: {"status": "local_candidate"})
    monkeypatch.setattr(a, "submit_generation", submit)
    assert a.generate(a.GenerationRequest(model="wan-2.1", prompt="test"))["status"] == "queued"
    assert not a.engine_request_lock.locked()

def test_release_lock(monkeypatch):
    def release():
        assert a.engine_request_lock.locked()
        return {"status": "requested"}
    monkeypatch.setattr(a, "release_memory", release)
    assert a.release_gpu_memory()["status"] == "requested"
    assert not a.engine_request_lock.locked()
