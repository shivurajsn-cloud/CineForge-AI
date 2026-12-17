"""Run from repository root. Default is read-only; downloads require opt-in."""
import argparse
import json
from wan22_weights import wan22_weights_plan
from wan22_download_preflight import preflight
from wan22_download import install
from wan22_live_metadata import verify

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comfyui_root")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args(argv)
    entries = wan22_weights_plan()["files"]
    if args.download:
        evidence = verify()
        if evidence.get("status") != "supplied_metadata_matches" or evidence.get("source_authenticated") is not True:
            print(json.dumps({"status": "download_blocked", "download_started": False, "metadata": evidence}, indent=2))
            return 1
    result = (install(args.comfyui_root, entries, download=True)
              if args.download else preflight(args.comfyui_root, entries))
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
