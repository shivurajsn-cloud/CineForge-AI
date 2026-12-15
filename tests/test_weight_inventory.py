import pytest
import model_readiness as m

@pytest.mark.parametrize("choices,status", [(["a.safetensors"],"advertised_files_available"), (["b.safetensors"],"missing_files"), ("STRING","inventory_incomplete")])
def test_inventory(monkeypatch, choices, status):
    monkeypatch.setattr(m,"load_workflow",lambda model: {"1":{"class_type":"UNETLoader","inputs":{"unet_name":"a.safetensors"}}})
    monkeypatch.setattr(m,"fetch_engine",lambda path: {"status":"connected","data":{"UNETLoader":{"input":{"required":{"unet_name":[choices]}}}}})
    result = m.weight_inventory("wan-2.1")
    assert result["status"] == status
    assert result["weights_verified"] is False

def test_no_workflow(monkeypatch):
    monkeypatch.setattr(m,"load_workflow",lambda model: None)
    assert m.weight_inventory("wan-2.1")["status"] == "workflow_not_available"
