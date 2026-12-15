from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app import app
from credit_selection import selection_plan

def test_selection():
    now = datetime(2026, 12, 15, tzinfo=timezone.utc)
    base = dict(balance=20, required_credits=10, free_balance_verified=True, zero_cost_verified=True)
    rows = [dict(base, id="later", expires_at="2026-12-17T00:00:00Z"),
            dict(base, id="soon", expires_at="2026-12-15T01:00:00Z"),
            dict(base, id="expired", expires_at="2026-12-14T00:00:00Z"),
            dict(base, id="unknown", expires_at=None),
            dict(base, id="paid", expires_at="2026-12-15T00:01:00Z", zero_cost_verified=False)]
    result = selection_plan(rows, now)
    assert result["candidate"] == "soon"
    assert not result["external_generation_authorized"]
    assert selection_plan(rows[2:], now)["next_action"] == "check_local_gpu"

def test_live_registry_fails_closed():
    result = TestClient(app).get("/api/credits/selection").json()
    assert result["candidate"] is None
    assert result["next_action"] == "check_local_gpu"
    assert not result["paid_usage_enabled"]
