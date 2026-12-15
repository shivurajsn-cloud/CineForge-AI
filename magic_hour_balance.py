import os
import httpx

URL = "https://api.magichour.ai/v1/account"
OFFER = {"signup_credits": 300, "daily_credits": 100, "basic_lifetime_claim_limit": 7,
         "source": "https://help.magichour.ai/en/articles/12612555-understanding-credits",
         "automatic_claim_verified": False, "commercial_free_use": False}

def probe_account():
    result = {"provider": "magichour", "free_balance": None, "claim_enabled": False,
              "offer": dict(OFFER)}
    if os.getenv("CINEFORGE_MAGICHOUR_BALANCE_OPT_IN") != "1":
        return {**result, "status": "disabled"}
    key = os.getenv("CINEFORGE_MAGICHOUR_API_KEY", "").strip()
    if not key:
        return {**result, "status": "not_configured"}
    try:
        response = httpx.get(URL, headers={"Authorization": "Bearer " + key},
                             timeout=10, follow_redirects=False)
        response.raise_for_status()
        data = response.json()
        return {**result, "status": "account_response_received" if isinstance(data, dict) else "unverified_response",
                "balance_verified": False}
    except (httpx.HTTPError, ValueError):
        return {**result, "status": "request_unconfirmed"}

if __name__ == "__main__":
    import json
    print(json.dumps(probe_account()))
