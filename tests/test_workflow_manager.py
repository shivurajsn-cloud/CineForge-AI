import workflow_manager as wm

def test_runtime(monkeypatch):
    monkeypatch.setattr(wm, "fetch_engine", lambda path: {"status": "connected", "data": {"devices": [{"name": "Test GPU", "type": "cuda", "vram_total": 100, "vram_free": 80}]}})
    assert wm.runtime_info()["devices"][0]["name"] == "Test GPU"

def test_nodes(monkeypatch):
    monkeypatch.setattr(wm, "fetch_engine", lambda path: {"status": "connected", "data": {"NodeB": {}, "NodeA": {}}})
    assert wm.available_nodes()["nodes"] == ["NodeA", "NodeB"]

def test_job(monkeypatch):
    monkeypatch.setattr(wm, "fetch_engine", lambda path: {"status": "connected", "data": {"job1": {"status": {"status_str": "success", "completed": True}}}})
    assert wm.job_status("job1") == {"status": "success", "completed": True}
    assert wm.job_status("job2") == {"status": "not_in_history"}

def test_invalid_job():
    assert wm.job_status("../system_stats") == {"status": "invalid_job_id"}

def test_unconfigured(monkeypatch):
    monkeypatch.delenv("COMFYUI_URL", raising=False)
    assert wm.runtime_info() == {"status": "not_configured"}
