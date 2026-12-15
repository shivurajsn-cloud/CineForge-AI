from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app import app
from credit_expiry import classify_expiry

def test_boundaries():
    now = datetime(2026, 12, 15, tzinfo=timezone.utc)
    assert classify_expiry("2026-12-15T00:00:00Z", now) == "expired"
    assert classify_expiry("2026-12-16T00:00:00Z", now) == "expiring_soon"
    assert classify_expiry("2026-12-16T00:00:01Z", now) == "not_expired"
    assert classify_expiry("2026-12-15T05:30:00+05:30", now) == "expired"
    for value in (None, "bad", "2026-12-16", "2026-12-16T00:00:00"):
        assert classify_expiry(value, now) == "unknown"

def test_registry_expiry():
    result = TestClient(app).get("/api/credits/expiry").json()
    assert result["providers"]
    assert not result["live_checked"]
    assert all(p["expiry_status"] == "unknown" and not p["generation_authorized"] for p in result["providers"])
