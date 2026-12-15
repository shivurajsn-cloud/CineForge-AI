import model_selector as m

def test_missing_gpu(monkeypatch):
    monkeypatch.setattr(m, "gpu_plan", lambda: {"status":"unreachable"})
    assert m.recommend_model()["status"] == "gpu_unavailable"

def test_missing_workflow(monkeypatch):
    monkeypatch.setattr(m, "gpu_plan", lambda: {"status":"connected","mode":"balanced"})
    monkeypatch.setattr(m, "load_workflow", lambda model: None)
    assert m.recommend_model()["status"] == "workflow_not_available"

def test_candidate(monkeypatch):
    monkeypatch.setattr(m, "gpu_plan", lambda: {"status":"connected","mode":"balanced"})
    monkeypatch.setattr(m, "load_workflow", lambda model: {"1":{}} if model=="ltx-video" else None)
    result = m.recommend_model()
    assert result["model"] == "ltx-video"
    assert result["generation_ready"] is False
