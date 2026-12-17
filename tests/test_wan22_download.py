import hashlib
import io
from types import SimpleNamespace
import pytest
import wan22_download as d
from wan22_download_preflight import ALLOWED

@pytest.fixture
def setup(tmp_path, monkeypatch):
    (tmp_path / "main.py").touch()
    entries = [dict(folder=f, filename=n, size=3,
                    sha256=hashlib.sha256(b"abc").hexdigest(), revision="a"*40)
               for f,n in sorted(ALLOWED)]
    monkeypatch.setattr(d.shutil, "disk_usage", lambda p: SimpleNamespace(free=2**32))
    monkeypatch.setattr(d, "wan22_weights_plan", lambda: {"files": entries})
    monkeypatch.setattr(d, "verify", lambda: {"status": "supplied_metadata_matches", "source_authenticated": True})
    return tmp_path, entries

def test_explicit_permission(setup, monkeypatch):
    monkeypatch.setattr(d.urllib.request, "urlopen", lambda *a, **k: pytest.fail("network"))
    with pytest.raises(ValueError):
        d.install(*setup)

def test_download_and_reuse(setup, monkeypatch):
    calls = []
    def fetch(url, **kwargs):
        calls.append(url)
        return io.BytesIO(b"abc")
    monkeypatch.setattr(d.urllib.request, "urlopen", fetch)
    result = d.install(*setup, download=True)
    assert result["pending_bytes"] == 0
    assert len(calls) == 3
    assert all("/resolve/" + "a"*40 + "/" in url for url in calls)
    d.install(*setup, download=True)
    assert len(calls) == 3

@pytest.mark.parametrize("payload", [b"ab", b"abcd", b"xyz"])
def test_bad_download_preserves_existing(setup, monkeypatch, payload):
    root, entries = setup
    entry = entries[0]
    target = root / "models" / entry["folder"] / entry["filename"]
    target.parent.mkdir(parents=True)
    target.write_bytes(b"old")
    monkeypatch.setattr(d.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(payload))
    with pytest.raises(OSError):
        d.install(root, entries, download=True)
    assert target.read_bytes() == b"old"
    assert not list(root.rglob("*.part"))

def test_connection_failure(setup, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("offline")
    monkeypatch.setattr(d.urllib.request, "urlopen", fail)
    with pytest.raises(OSError):
        d.install(*setup, download=True)
    assert not list(setup[0].rglob("*.part"))

def test_disk_failure(setup, monkeypatch):
    monkeypatch.setattr(d.shutil, "disk_usage", lambda p: SimpleNamespace(free=0))
    monkeypatch.setattr(d.urllib.request, "urlopen", lambda *a, **k: pytest.fail("network"))
    with pytest.raises(OSError):
        d.install(*setup, download=True)
