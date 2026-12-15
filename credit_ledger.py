import sqlite3
from contextlib import closing
from credit_collector import PROVIDERS

def reserve_claim(database, provider, account_id, offer_period):
    """Internal reservation primitive; does not send or authorize a claim."""
    if provider not in PROVIDERS:
        raise ValueError("Unknown provider")
    for value in (account_id, offer_period):
        if not isinstance(value, str) or not value.strip() or len(value) > 200:
            raise ValueError("Invalid claim identity")
    with closing(sqlite3.connect(database, timeout=10)) as conn:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS claim_reservations (
                provider TEXT NOT NULL, account_id TEXT NOT NULL,
                offer_period TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (provider, account_id, offer_period)
            )""")
            cursor = conn.execute(
                "INSERT OR IGNORE INTO claim_reservations (provider, account_id, offer_period) VALUES (?, ?, ?)",
                (provider, account_id, offer_period))
            return cursor.rowcount == 1


def reservation_history(database, limit=100):
    """Local diagnostic history; reservations are not successful claims."""
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("Invalid history limit")
    with closing(sqlite3.connect(database, timeout=10)) as conn:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='claim_reservations'"
        ).fetchone()
        if not exists:
            return []
        rows = conn.execute(
            "SELECT provider, offer_period, created_at FROM claim_reservations "
            "ORDER BY created_at DESC, rowid DESC LIMIT ?", (limit,)
        ).fetchall()
    return [{"provider": p, "offer_period": period, "reserved_at_utc": created,
             "status": "reserved", "collected_credits": None,
             "collection_verified": False} for p, period, created in rows]
