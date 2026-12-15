from datetime import datetime, timezone, timedelta

def classify_expiry(expires_at, now=None):
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Timezone-aware clock required")
    if not isinstance(expires_at, str):
        return "unknown"
    try:
        expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        if expiry.tzinfo is None or expiry.utcoffset() is None:
            return "unknown"
        remaining = expiry - now
    except (ValueError, OverflowError):
        return "unknown"
    if remaining <= timedelta(0):
        return "expired"
    if remaining <= timedelta(hours=24):
        return "expiring_soon"
    return "not_expired"

def expiry_review(providers, now=None):
    if now is None:
        now = datetime.now(timezone.utc)
    return [{"id": p["id"], "expires_at": p.get("expires_at"),
             "expiry_status": classify_expiry(p.get("expires_at"), now),
             "generation_authorized": False} for p in providers]
