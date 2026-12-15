import os
import uuid
import httpx

URL = "https://app-api.pixverse.ai/openapi/v2/account/balance"

def probe_account():
    result = {"provider": "pixverse", "free_balance": None, "claim_enabled": False}
    if os.getenv("CINEFORGE_PIXVERSE_BALANCE_OPT_IN") != "1":
        return {**result, "status": "disabled"}
    key = os.getenv("CINEFORGE_PIXVERSE_API_KEY", "").strip()
    if not key:
        return {**result, "status": "not_configured"}
    try:
        response = httpx.get(URL, headers={"API-KEY": key, "Ai-trace-id": str(uuid.uuid4())},
                             timeout=10, follow_redirects=False)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict) and type(data.get("ErrCode")) is int and data["ErrCode"] == 0 and isinstance(data.get("Resp"), dict):
            return {**result, "status": "account_response_received", "balance_verified": False}
        return {**result, "status": "unverified_response"}
    except (httpx.HTTPError, ValueError):
        return {**result, "status": "request_unconfirmed"}

if __name__ == "__main__":
    import json
    print(json.dumps(probe_account()))
