import httpx
import generation_queue as g

def test_unknown_model():
    assert g.submit_generation("../bad", "scene") == {"status": "invalid_request"}

def test_missing_workflow(monkeypatch):
    monkeypatch.setattr(g, "load_workflow", lambda model: None)
    assert g.submit_generation("wan-2.1", "scene") == {"status": "workflow_not_available"}

def test_submission(monkeypatch):
    monkeypatch.setenv("COMFYUI_URL", "http://localhost:8188")
    monkeypatch.setattr(g, "load_workflow", lambda model: {"1": {"inputs": {"text": "__CINEFORGE_PROMPT__"}}})
    def post(url, **kwargs):
        assert url == "http://localhost:8188/prompt"
        assert kwargs["json"]["prompt"]["1"]["inputs"]["text"] == "ocean"
        return httpx.Response(200, json={"prompt_id": "job1"}, request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", post)
    assert g.submit_generation("wan-2.1", "ocean") == {"status": "queued", "job_id": "job1"}

def test_invalid_template(monkeypatch):
    monkeypatch.setattr(g, "load_workflow", lambda model: {"1": {"inputs": {}}})
    assert g.submit_generation("wan-2.1", "scene") == {"status": "invalid_workflow"}
