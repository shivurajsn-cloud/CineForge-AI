import video_outputs as v

def test_outputs(monkeypatch):
    monkeypatch.setattr(v, "fetch_engine", lambda path: {"status": "connected", "data": {"job1": {"outputs": {"1": {"gifs": [
        {"filename": "scene.mp4", "subfolder": "clips", "type": "output"},
        {"filename": "../secret.mp4", "type": "output"},
        {"filename": "scene.png", "type": "output"},
        {"filename": "temp.mp4", "type": "temp"},
        {"filename": "bad.mp4", "subfolder": "../private", "type": "output"}
    ]}}}}})
    assert v.video_outputs("job1") == {"status": "connected", "videos": [{"filename": "scene.mp4", "subfolder": "clips", "type": "output"}]}
    assert v.video_outputs("job2") == {"status": "not_in_history"}

def test_invalid_job():
    assert v.video_outputs("../bad") == {"status": "invalid_job_id"}

def test_offline(monkeypatch):
    monkeypatch.setattr(v, "fetch_engine", lambda path: {"status": "unreachable"})
    assert v.video_outputs("job1") == {"status": "unreachable"}
