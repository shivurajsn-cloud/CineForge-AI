"""Compare supplied publisher metadata; no network or generation."""
from wan22_weights import wan22_weights_plan

def compare_metadata(payload):
    plan = wan22_weights_plan()
    issues = []
    if not isinstance(payload, dict):
        payload = {}
    if payload.get("id") != "Comfy-Org/Wan-2.2":
        issues.append("repository_mismatch")
    if payload.get("sha") != plan["files"][0]["revision"]:
        issues.append("revision_mismatch")
    siblings = payload.get("siblings")
    siblings = siblings if isinstance(siblings, list) else []
    for entry in plan["files"]:
        path = "split_files/" + entry["folder"] + "/" + entry["filename"]
        matches = [s for s in siblings if isinstance(s, dict) and s.get("rfilename") == path]
        if len(matches) != 1:
            issues.append(path + ": missing_or_duplicate")
            continue
        lfs = matches[0].get("lfs")
        if not isinstance(lfs, dict) or lfs.get("sha256") != entry["sha256"] or lfs.get("size") != entry["size"]:
            issues.append(path + ": metadata_mismatch")
    return {"status": "metadata_mismatch" if issues else "supplied_metadata_matches",
            "issues": issues, "source_authenticated": False,
            "generation_enabled": False, "download_started": False,
            "paid_api_enabled": False}
