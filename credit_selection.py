from credit_expiry import classify_expiry
from datetime import datetime, timezone

def selection_plan(providers, now=None):
    now = now or datetime.now(timezone.utc)
    candidates = []
    for p in providers:
        balance = p.get("balance")
        cost = p.get("required_credits")
        expiry = classify_expiry(p.get("expires_at"), now)
        if (p.get("free_balance_verified") is True
                and p.get("zero_cost_verified") is True
                and type(balance) is int and type(cost) is int
                and balance >= cost > 0
                and expiry in ("expiring_soon", "not_expired")):
            candidates.append(p)
    candidates.sort(key=lambda p: datetime.fromisoformat(p["expires_at"].replace("Z", "+00:00")))
    return {"candidate": candidates[0]["id"] if candidates else None,
            "next_action": "review_free_candidate" if candidates else "check_local_gpu",
            "external_generation_authorized": False,
            "paid_usage_enabled": False}
