from concurrent.futures import ThreadPoolExecutor
from threading import Event
import pytest
import wan22_download as d

@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "wan22_weights_plan", lambda: {"files": []})
    monkeypatch.setattr(d, "verify", lambda: {"status": "supplied_metadata_matches", "source_authenticated": True})
    (tmp_path / "main.py").touch()
    return tmp_path

def test_existing_lock(root, monkeypatch):
    lock = root / ".cineforge-wan22-download.lock"
    lock.write_text("existing")
    monkeypatch.setattr(d, "_install", lambda *a, **k: pytest.fail("unexpected install"))
    with pytest.raises(RuntimeError, match="Download locked"):
        d.install(root, [], download=True)
    assert lock.read_text() == "existing"

def test_release_on_failure(root, monkeypatch):
    def fail(*a, **k):
        raise OSError("offline")
    monkeypatch.setattr(d, "_install", fail)
    with pytest.raises(OSError):
        d.install(root, [], download=True)
    assert not (root / ".cineforge-wan22-download.lock").exists()

def test_concurrent_requests(root, monkeypatch):
    entered, release = Event(), Event()
    def install(*a, **k):
        entered.set()
        assert release.wait(5)
        return "ok"
    monkeypatch.setattr(d, "_install", install)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(d.install, root, [], download=True)
        try:
            assert entered.wait(5)
            with pytest.raises(RuntimeError, match="Download locked"):
                d.install(root, [], download=True)
        finally:
            release.set()
        assert future.result(timeout=5) == "ok"
    assert not (root / ".cineforge-wan22-download.lock").exists()
    assert d.install(root, [], download=True) == "ok"

def test_no_consent_no_lock(root):
    with pytest.raises(ValueError):
        d.install(root, [])
    assert not (root / ".cineforge-wan22-download.lock").exists()
