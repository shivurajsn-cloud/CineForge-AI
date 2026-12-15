import model_readiness as m
import pytest

@pytest.mark.parametrize("nodes,status", [([], "missing_nodes"), (["Sampler"], "nodes_available")])
def test_nodes(monkeypatch, nodes, status):
    monkeypatch.setattr(m, "load_workflow", lambda model: {"1":{"class_type":"Sampler","inputs":{}}})
    monkeypatch.setattr(m, "available_nodes", lambda: {"status":"connected","nodes":nodes})
    result = m.model_readiness("wan-2.1")
    assert result["status"] == status
    assert result["generation_ready"] is False

def test_missing(monkeypatch):
    monkeypatch.setattr(m, "load_workflow", lambda model: None)
    assert m.model_readiness("wan-2.1")["status"] == "workflow_not_available"

def test_invalid():
    assert m.model_readiness("unknown")["status"] == "invalid_model"
