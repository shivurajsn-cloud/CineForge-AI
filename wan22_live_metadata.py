"""Read public publisher metadata only; never download weights."""
import json
import httpx
from wan22_metadata_check import compare_metadata

URL = "https://huggingface.co/api/models/Comfy-Org/Wan-2.2?blobs=true"
MAX_BYTES = 2 * 1024 * 1024

def verify():
    try:
        with httpx.Client(timeout=15, follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", URL) as response:
                response.raise_for_status()
                data = bytearray()
                for chunk in response.iter_bytes(chunk_size=65536):
                    if len(data) + len(chunk) > MAX_BYTES:
                        raise ValueError("metadata too large")
                    data.extend(chunk)
        result = compare_metadata(json.loads(data))
        result["source_authenticated"] = True
        return result
    except (httpx.HTTPError, ValueError):
        return {"status": "metadata_unavailable", "source_authenticated": False,
                "generation_enabled": False, "download_started": False,
                "paid_api_enabled": False}

if __name__ == "__main__":
    result = verify()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "supplied_metadata_matches" else 1)
