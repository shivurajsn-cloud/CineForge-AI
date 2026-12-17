import copy
import pytest
import wan22_download as d
from wan22_weights import wan22_weights_plan

@pytest.fixture
def root(tmp_path, monkeypatch):
    (tmp_path / "main.py").touch()
    monkeypatch.setattr(d, "_install", lambda *a, **k: pytest.fail("unexpected installer"))
    return tmp_path

@pytest.mark.parametrize("evidence", [
    {"status": "metadata_unavailable"},
    {"status": "metadata_mismatch", "source_authenticated": True},
    {"status": "supplied_metadata_matches", "source_authenticated": False},
])
def test_failed_metadata_blocks_install(root, monkeypatch, evidence):
    monkeypatch.setattr(d, "verify", lambda: evidence)
    with pytest.raises(OSError, match="Publisher metadata verification failed"):
        d.install(root, wan22_weights_plan()["files"], download=True)
    assert not (root / ".cineforge-wan22-download.lock").exists()
    assert not (root / "models").exists()

def test_modified_manifest_blocks_before_network(root, monkeypatch):
    entries = copy.deepcopy(wan22_weights_plan()["files"])
    entries[0]["size"] += 1
    monkeypatch.setattr(d, "verify", lambda: pytest.fail("unexpected metadata request"))
    with pytest.raises(ValueError, match="Configured manifest required"):
        d.install(root, entries, download=True)
    assert not (root / ".cineforge-wan22-download.lock").exists()

def test_verifier_exception_releases_lock(root, monkeypatch):
    def fail():
        raise RuntimeError("verification interrupted")
    monkeypatch.setattr(d, "verify", fail)
    with pytest.raises(RuntimeError, match="verification interrupted"):
        d.install(root, wan22_weights_plan()["files"], download=True)
    assert not (root / ".cineforge-wan22-download.lock").exists()
