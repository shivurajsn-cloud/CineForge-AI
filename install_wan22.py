"""Run from repository root. Default is read-only; downloads require opt-in."""
import argparse
import json
from wan22_weights import wan22_weights_plan
from wan22_download_preflight import preflight
from wan22_download import install

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comfyui_root")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args(argv)
    entries = wan22_weights_plan()["files"]
    result = (install(args.comfyui_root, entries, download=True)
              if args.download else preflight(args.comfyui_root, entries))
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
