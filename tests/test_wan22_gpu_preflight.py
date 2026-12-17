import pytest
from wan22_gpu_preflight import evaluate_preflight
from wan22_weights import wan22_weights_plan

def evidence():
    return [
        {"status": "local_candidate", "gpu": {"free_gib": 10}},
        {"pending_bytes": 0, "files": [
            {"filename": e["filename"], "verified": True}
            for e in wan22_weights_plan()["files"]]},
        {"status": "partial_schema_match", "issues": []},
        {"status": "connected", "data": {"queue_running": [], "queue_pending": []}},
    ]

def test_all_checks_never_authorize_generation():
    result = evaluate_preflight(*evidence())
    assert all(result["checks"].values())
    assert result["status"] == "blocked"
    assert "independent_publisher_metadata_verification_required" in result["blockers"]
    for flag in ("generation_enabled", "generation_started", "memory_safety_verified",
                 "t4_verified", "paid_api_enabled", "download_started"):
        assert result[flag] is False

def test_missing_evidence():
    assert not any(evaluate_preflight(None, None, None, None)["checks"].values())

@pytest.mark.parametrize("free", [0, -1, True, float("nan"), float("inf"), "10"])
def test_invalid_memory(free):
    args = evidence()
    args[0]["gpu"]["free_gib"] = free
    assert not evaluate_preflight(*args)["checks"]["gpu_memory_reported"]

def test_corrupt_weight():
    args = evidence()
    args[1]["files"][0]["verified"] = False
    assert not evaluate_preflight(*args)["checks"]["files_match_configured_hashes"]

def test_duplicate_weight():
    args = evidence()
    args[1]["files"][1] = args[1]["files"][0]
    assert not evaluate_preflight(*args)["checks"]["files_match_configured_hashes"]

def test_schema_issue():
    args = evidence()
    args[2]["issues"] = ["invalid input"]
    assert not evaluate_preflight(*args)["checks"]["partial_schema_match"]

@pytest.mark.parametrize("field", ["queue_running", "queue_pending"])
def test_busy_queue(field):
    args = evidence()
    args[3]["data"][field] = ["job"]
    assert not evaluate_preflight(*args)["checks"]["queue_reported_idle"]

@pytest.mark.parametrize("free, expected", [(7.99, False), (8, True), (14.56, True), (None, False)])
def test_experimental_memory_floor(free, expected):
    args = evidence()
    args[0]["gpu"]["free_gib"] = free
    result = evaluate_preflight(*args)
    assert result["checks"]["experimental_memory_floor_met"] is expected
    assert result["memory_safety_verified"] is False
    assert result["generation_enabled"] is False
