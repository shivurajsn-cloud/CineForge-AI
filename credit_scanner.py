from datetime import datetime, timezone
from credit_collector import credit_status

def scan_credit_policies():
    now = datetime.now(timezone.utc)
    items = []
    for provider in credit_status()["providers"]:
        policy = provider.get("policy") or {}
        daily = policy.get("web_daily_advertised")
        manual = type(daily) is int and daily > 0 and policy.get("claim_method") == "manual_login"
        items.append({"id": provider["id"],
                      "action": "check_manual_login_offer" if manual else "verify_provider_policy",
                      "advertised_daily_credits": daily,
                      "source": policy.get("source"),
                      "claimable": None, "collected": None})
    return {"checked_at": now.isoformat(), "scan_type": "stored_policy_only",
            "live_checked": False, "scheduled": False, "providers": items}
