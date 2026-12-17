import pytest
from wan22_schema_check import inspect_schema
from wan22_smoke_plan import smoke_plan

def fixture_schema():
    data = {}
    for node in smoke_plan()["workflow"].values():
        fields = {}
        for name, value in node["inputs"].items():
            kind = ("INT" if type(value) is int else "FLOAT" if type(value) is float
                    else "STRING" if isinstance(value, str) else "LINK")
            fields[name] = [kind]
        data[node["class_type"]] = {"input": {"required": fields}, "output": ["LINK"]}
    return data

def test_partial_match_never_enables_generation():
    result = inspect_schema(fixture_schema())
    assert result["status"] == "partial_schema_match"
    assert not result["issues"]
    for flag in ("workflow_verified", "generation_enabled", "generation_started", "t4_verified"):
        assert result[flag] is False

@pytest.mark.parametrize("data", [None, {}, {"UNETLoader": {"input": []}}])
def test_unavailable_schema(data):
    assert inspect_schema(data)["status"] == "schema_issues"

def test_required_input():
    data = fixture_schema()
    data["KSampler"]["input"]["required"]["extra"] = ["INT"]
    assert "8: missing required input extra" in inspect_schema(data)["issues"]

def test_model_choice():
    data = fixture_schema()
    data["UNETLoader"]["input"]["required"]["unet_name"] = ["COMBO", {"options": ["other.safetensors"]}]
    assert "1: unavailable choice unet_name" in inspect_schema(data)["issues"]

def test_resolution_limit():
    data = fixture_schema()
    data["Wan22ImageToVideoLatent"]["input"]["required"]["width"] = ["INT", {"max": 256}]
    assert "6: invalid numeric input width" in inspect_schema(data)["issues"]

def test_invalid_link(monkeypatch):
    import wan22_schema_check as validator
    plan = smoke_plan()
    plan["workflow"]["8"]["inputs"]["model"] = ["999", 0]
    monkeypatch.setattr(validator, "smoke_plan", lambda: plan)
    assert "8: invalid link model" in inspect_schema(fixture_schema())["issues"]

@pytest.mark.parametrize("outputs, issue", [([], "unavailable output"), (["WRONG"], "incompatible output type"), (None, "unavailable output")])
def test_link_output_validation(outputs, issue):
    data = fixture_schema()
    data["ModelSamplingSD3"]["output"] = outputs
    result = inspect_schema(data)
    assert f"8: {issue} model" in result["issues"]
    assert result["generation_enabled"] is False
