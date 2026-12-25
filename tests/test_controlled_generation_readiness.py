import json
import pytest
import controlled_generation_readiness as readiness
from recovered_engine_session import ReadOnlyEngineSession
from controlled_wan22_job import prepare_test_job
from wan22_inventory import LOADERS
from wan22_weights import wan22_weights_plan

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    assert readiness.check_generation_readiness(None, "test", approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "session", "job", "models", "nodes", "inventory", "gpu", "queue"])
def test_readiness(monkeypatch, fault):
    session = ReadOnlyEngineSession({}, {})
    job = prepare_test_job("test", approved=True)
    graph = json.loads(job["payload"])["prompt"]
    nodes = {node["class_type"]: {} for node in graph.values()}
    for entry in wan22_weights_plan()["files"]:
        loader, field = LOADERS[entry["folder"]]
        nodes[loader] = {"input":{"required":{field:[[entry["filename"]], {}]}}}
    if fault == "nodes":
        nodes.pop("KSampler")
    if fault == "inventory":
        nodes["UNETLoader"] = {}
    def query(endpoint):
        if endpoint == "/object_info":
            return nodes
        if endpoint == "/system_stats":
            return {"devices":[{"type":"cuda", "vram_total":15*1024**3,
                                "vram_free":(1 if fault=="gpu" else 10)*1024**3}]}
        assert endpoint == "/queue"
        return {"queue_running":[1] if fault=="queue" else [], "queue_pending":[]}
    monkeypatch.setattr(session, "query", query)
    monkeypatch.setattr(readiness, "verify_models", lambda: dict(
        model_integrity_verified=fault!="models",
        model_checks=dict.fromkeys(readiness.MODELS,"VERIFIED")))
    result = readiness.check_generation_readiness(
        None if fault=="session" else session, "" if fault=="job" else "test", approved=True)
    assert result["preliminary_ready"] is (fault is None)
    assert result["submitted"] is False
    assert result["real_generation_enabled"] is False
    if fault is None:
        assert result["payload_sha256"] == job["payload_sha256"]
        assert result["gpu"]["capacity_verified"] is False
    else:
        assert result["failed_stage"] == ("nodes" if fault=="inventory" else fault)
