"""Print experimental workflow JSON for inspection, not execution."""
import argparse
import json
from wan22_smoke_plan import smoke_plan

def export_payload():
    plan = smoke_plan()
    return {
        "status": "inspection_only",
        "experimental_workflow": plan["workflow"],
        "required_checks": plan["required_checks"],
        "generation_enabled": False,
        "generation_started": False,
        "download_started": False,
        "paid_api_enabled": False,
        "publisher_metadata_independently_verified": False,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(export_payload(), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
