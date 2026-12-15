import hashlib
import io
import json
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import download_wan as d

@pytest.mark.parametrize("corrupt", [False, True])
def test_download_integrity(tmp_path, monkeypatch, corrupt):
    (tmp_path / "main.py").touch()
    monkeypatch.setattr(d, "FILES", (("vae", "test.safetensors"),))
    payload = b"test weights"
    expected = hashlib.sha256(payload).hexdigest()
    metadata = {"sha": "a" * 40, "siblings": [
        {"rfilename": "split_files/vae/test.safetensors",
         "lfs": {"sha256": expected, "size": len(payload)}}]}
    calls = []
    def fetch(url, **kwargs):
        if "/api/models/" in url:
            return io.BytesIO(json.dumps(metadata).encode())
        calls.append(url)
        return io.BytesIO(b"x" * len(payload) if corrupt else payload)
    monkeypatch.setattr(d.urllib.request, "urlopen", fetch)
    from collections import namedtuple
    usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(d.shutil, "disk_usage", lambda path: usage(20*1024**3, 0, 20*1024**3))
    target = tmp_path / "models/vae/test.safetensors"
    if corrupt:
        with pytest.raises(OSError, match="SHA256 mismatch"):
            d.install(tmp_path)
        assert not target.exists()
        assert not target.with_suffix(".safetensors.part").exists()
    else:
        d.install(tmp_path)
        assert target.read_bytes() == payload
        d.install(tmp_path)
        assert len(calls) == 1
