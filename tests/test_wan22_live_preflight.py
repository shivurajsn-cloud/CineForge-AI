import pytest
import wan22_live_preflight as live

def test_offline_skips_probes(monkeypatch):
    monkeypatch.setattr(live, "fallback_plan", lambda: {"status": "waiting"})
    def forbidden(*args):
        pytest.fail("offline runtime must not probe")
    monkeypatch.setattr(live, "preflight", forbidden)
    monkeypatch.setattr(live, "fetch_engine", forbidden)
    result = live.live_preflight("/unused")
    assert result["status"] == "blocked"
    assert not any(result["checks"].values())

@pytest.fixture
def runtime(monkeypatch):
    monkeypatch.setattr(live, "fallback_plan", lambda: {"status": "local_candidate", "gpu": {"free_gib": 10}})
    monkeypatch.setattr(live, "inspect_schema", lambda data: {"status": "partial_schema_match", "issues": []} if data == {"test": True} else {})
    def fetch(path):
        if path == "/object_info":
            return {"status": "connected", "data": {"test": True}}
        assert path == "/queue"
        return {"status": "connected", "data": {"queue_running": [], "queue_pending": []}}
    monkeypatch.setattr(live, "fetch_engine", fetch)

def test_connected_stays_blocked(monkeypatch, runtime):
    def weights(root, entries):
        assert root == "/local"
        return {"pending_bytes": 0, "files": [{"filename": e["filename"], "verified": True} for e in entries]}
    monkeypatch.setattr(live, "preflight", weights)
    result = live.live_preflight("/local")
    assert all(result["checks"].values())
    assert result["status"] == "blocked"
    assert result["generation_enabled"] is False

@pytest.mark.parametrize("error", [OSError, ValueError])
def test_file_failure(monkeypatch, runtime, error):
    def fail(*args):
        raise error("test")
    monkeypatch.setattr(live, "preflight", fail)
    result = live.live_preflight("/local")
    assert not result["checks"]["files_match_configured_hashes"]
    assert result["generation_started"] is False

def test_engine_unavailable(monkeypatch, runtime):
    monkeypatch.setattr(live, "preflight", lambda *args: {})
    monkeypatch.setattr(live, "fetch_engine", lambda path: {"status": "unreachable"})
    result = live.live_preflight("/local")
    assert not result["checks"]["partial_schema_match"]
    assert not result["checks"]["queue_reported_idle"]
    assert result["download_started"] is False
