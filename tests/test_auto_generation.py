import auto_generation as a
import pytest

@pytest.mark.parametrize("nodes,weights,expected", [
    ("missing_nodes","advertised_files_available","preflight_blocked"),
    ("nodes_available","missing_files","preflight_blocked"),
    ("nodes_available","advertised_files_available","queued"),
])
def test_preflight(monkeypatch,nodes,weights,expected):
    monkeypatch.setattr(a,"recommend_model",lambda: {"status":"candidate","model":"wan-2.1"})
    monkeypatch.setattr(a,"model_readiness",lambda model: {"status":nodes})
    monkeypatch.setattr(a,"weight_inventory",lambda model: {"status":weights})
    calls=[]
    def submit(model,prompt):
        calls.append((model,prompt))
        return {"status":"queued","job_id":"test"}
    monkeypatch.setattr(a,"submit_generation",submit)
    assert a.auto_generate("ocean")["status"] == expected
    assert calls == ([("wan-2.1","ocean")] if expected=="queued" else [])

def test_no_candidate(monkeypatch):
    monkeypatch.setattr(a,"recommend_model",lambda: {"status":"gpu_unavailable"})
    assert a.auto_generate("ocean")["status"] == "gpu_unavailable"
