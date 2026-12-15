from concurrent.futures import ThreadPoolExecutor
import pytest
from credit_ledger import reserve_claim

def test_persistent_reservation(tmp_path):
    db = tmp_path / "claims.sqlite"
    assert reserve_claim(db, "pixverse", "account-a", "daily:2026-12-15")
    assert not reserve_claim(db, "pixverse", "account-a", "daily:2026-12-15")
    assert reserve_claim(db, "pixverse", "account-a", "daily:2026-12-16")
    assert reserve_claim(db, "pixverse", "account-b", "daily:2026-12-15")

def test_concurrent_reservation(tmp_path):
    db = tmp_path / "claims.sqlite"
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: reserve_claim(db, "pixverse", "account-a", "daily:2026-12-15"), range(8)))
    assert sum(results) == 1

def test_invalid_provider(tmp_path):
    with pytest.raises(ValueError):
        reserve_claim(tmp_path / "claims.sqlite", "unknown", "account-a", "daily")
