import pytest
import httpx
from wan22_weights import wan22_weights_plan
from wan22_metadata_check import compare_metadata
import wan22_live_metadata

def fixture_payload():
    files = wan22_weights_plan()["files"]
    return {"id": "Comfy-Org/Wan-2.2", "sha": files[0]["revision"],
            "siblings": [{"rfilename": f"split_files/{e['folder']}/{e['filename']}",
                          "lfs": {"sha256": e["sha256"], "size": e["size"]}}
                         for e in files]}

def test_matching_fixture_is_not_authenticated():
    result = compare_metadata(fixture_payload())
    assert result["status"] == "supplied_metadata_matches"
    assert result["source_authenticated"] is False
    assert result["generation_enabled"] is False
    assert result["download_started"] is False

@pytest.mark.parametrize("fault", ["hash", "size", "revision", "repository", "missing", "duplicate"])
def test_mismatch(fault):
    p = fixture_payload()
    if fault == "hash":
        p["siblings"][0]["lfs"]["sha256"] = "0" * 64
    elif fault == "size":
        p["siblings"][0]["lfs"]["size"] += 1
    elif fault == "revision":
        p["sha"] = "0" * 40
    elif fault == "repository":
        p["id"] = "other/repo"
    elif fault == "missing":
        p["siblings"].pop()
    else:
        p["siblings"].append(p["siblings"][0])
    result = compare_metadata(p)
    assert result["status"] == "metadata_mismatch"
    assert result["download_started"] is False

def test_timeout(monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ConnectTimeout("mock timeout")
    monkeypatch.setattr(wan22_live_metadata.httpx, "Client", fail)
    result = wan22_live_metadata.verify()
    assert result["status"] == "metadata_unavailable"
    assert result["source_authenticated"] is False
    assert result["download_started"] is False
