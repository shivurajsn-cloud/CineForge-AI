import os
import httpx

URL = "https://api.vidu.com/ent/v2/credits"

def probe_account():
    result = {"provider": "vidu", "free_balance": None, "claim_enabled": False,
              "paid_generation_enabled": False}
    if os.getenv("CINEFORGE_VIDU_BALANCE_OPT_IN") != "1":
        return {**result, "status": "disabled"}
    key = os.getenv("CINEFORGE_VIDU_API_KEY", "").strip()
    if not key:
        return {**result, "status": "not_configured"}
    try:
        response = httpx.get(URL, headers={"Authorization": "Token " + key},
                             timeout=10, follow_redirects=False)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            return {**result, "status": "unverified_response"}
        rows = data.get("remains", data.get("remaining_credits"))
        if not isinstance(rows, list) or any(not isinstance(x, dict) or type(x.get("credit_remain")) is not int or x["credit_remain"] < 0 or x.get("type") not in {"test", "metered", "concurrent"} for x in rows):
            return {**result, "status": "unverified_response"}
        return {**result, "status": "account_response_received",
                "reported_packages": [{"type": x["type"], "credit_remain": x["credit_remain"]} for x in rows]}
    except (httpx.HTTPError, ValueError):
        return {**result, "status": "request_unconfirmed"}

if __name__ == "__main__":
    import json
    print(json.dumps(probe_account()))
