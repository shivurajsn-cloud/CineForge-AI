import hashlib
from collections import namedtuple
import pytest
import wan22_download_preflight as p

@pytest.fixture
def inventory(tmp_path):
    (tmp_path / "main.py").touch()
    entries = [
        dict(folder=folder, filename=name, size=3,
             sha256=hashlib.sha256(b"abc").hexdigest(), revision="a"*40)
        for folder, name in sorted(p.ALLOWED)
    ]
    return tmp_path, entries

def disk(monkeypatch, free):
    usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(p.shutil, "disk_usage", lambda path: usage(free, 0, free))

def test_missing_files(inventory, monkeypatch):
    root, entries = inventory
    disk(monkeypatch, 2**31)
    result = p.preflight(root, entries)
    assert result["pending_bytes"] == 9
    assert result["root_disk_sufficient"]
    assert not result["download_started"]
    assert not (root / "models").exists()

def test_reuse_and_corruption(inventory, monkeypatch):
    root, entries = inventory
    disk(monkeypatch, 2**31)
    for i, entry in enumerate(entries):
        path = root / "models" / entry["folder"] / entry["filename"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"abc" if i != 1 else b"xyz")
    result = p.preflight(root, entries)
    assert result["pending_bytes"] == 3
    assert sum(x["verified"] for x in result["files"]) == 2

def test_insufficient_disk(inventory, monkeypatch):
    disk(monkeypatch, 8)
    assert not p.preflight(*inventory)["root_disk_sufficient"]

@pytest.mark.parametrize("field,value", [
    ("sha256", None), ("revision", "main"), ("size", True),
    ("filename", "../bad.safetensors"),
])
def test_bad_metadata(inventory, field, value):
    root, entries = inventory
    entries[0][field] = value
    with pytest.raises(ValueError):
        p.preflight(root, entries)

def test_duplicate(inventory):
    root, entries = inventory
    with pytest.raises(ValueError):
        p.preflight(root, entries + entries[:1])

def test_incomplete(inventory):
    root, entries = inventory
    with pytest.raises(ValueError):
        p.preflight(root, entries[:2])
