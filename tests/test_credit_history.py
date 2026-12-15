import pytest
from credit_ledger import reserve_claim, reservation_history

def test_history(tmp_path):
    db = tmp_path / "claims.sqlite"
    assert reservation_history(db) == []
    assert reserve_claim(db, "pixverse", "private-account", "daily:2026-12-15")
    assert not reserve_claim(db, "pixverse", "private-account", "daily:2026-12-15")
    rows = reservation_history(db)
    assert len(rows) == 1
    assert rows[0]["provider"] == "pixverse"
    assert rows[0]["status"] == "reserved"
    assert rows[0]["collected_credits"] is None
    assert not rows[0]["collection_verified"]
    assert "private-account" not in str(rows)
    with pytest.raises(ValueError):
        reservation_history(db, 0)
