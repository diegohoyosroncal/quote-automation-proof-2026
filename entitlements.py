"""Subscription entitlement gate. No checkout, billing or webhook provider connected.

Accounts must be provisioned offline from a verified billing source.
Never use this module as evidence that a payment occurred.
"""
from contextlib import closing
import hashlib
import hmac
import os
import sqlite3
import time
from pathlib import Path

def _db():
    path = os.environ.get("ENTITLEMENTS_DB", "")
    if not path:
        raise RuntimeError("ENTITLEMENTS_DB not configured")
    return sqlite3.connect(path, timeout=5)

def initialize():
    with closing(_db()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS entitlements (
            customer_id TEXT PRIMARY KEY,
            key_hash TEXT NOT NULL UNIQUE,
            paid_until INTEGER NOT NULL,
            billing_reference TEXT NOT NULL
        )""")

def is_active(api_key, now=None):
    """Fail closed: only preprovisioned, nonexpired subscriptions can process."""
    if not api_key or len(api_key) > 256:
        return False
    digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
    try:
        with closing(_db()) as db, db:
            row = db.execute("SELECT paid_until FROM entitlements WHERE key_hash = ?", (digest,)).fetchone()
        return bool(row and row[0] > (time.time() if now is None else now))
    except (sqlite3.Error, RuntimeError, OSError):
        return False

def provision_verified(customer_id, api_key, paid_until, billing_reference):
    """For future trusted payment reconciliation only. Never call from public HTTP."""
    if not customer_id or not billing_reference or not api_key or len(api_key) < 32:
        raise ValueError("Missing verified billing reference or secure API key")
    if not isinstance(paid_until, int) or paid_until <= int(time.time()):
        raise ValueError("Subscription must expire in the future")
    digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
    with closing(_db()) as db, db:
        db.execute("""INSERT INTO entitlements(customer_id,key_hash,paid_until,billing_reference)
            VALUES(?,?,?,?) ON CONFLICT(customer_id) DO UPDATE SET
            key_hash=excluded.key_hash,paid_until=excluded.paid_until,
            billing_reference=excluded.billing_reference""",
            (customer_id, digest, paid_until, billing_reference))
