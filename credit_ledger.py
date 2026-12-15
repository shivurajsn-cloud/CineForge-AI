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
