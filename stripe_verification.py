"""Verify Stripe webhook signatures and parse invoice payment facts; no auto-provisioning.

This module does not establish that Stripe is connected or a real payment occurred.
"""
import hashlib
import hmac
import json
import os
import time

def verified_invoice_paid(payload: bytes, signature: str, secret: str, now=None):
    if not secret or not signature or len(payload) > 262144:
        return None
    parts = {}
    for part in signature.split(","):
        k, sep, v = part.partition("=")
        if sep and k in ("t", "v1"):
            parts.setdefault(k, []).append(v)
    try:
        timestamp = int(parts.get("t", [""])[0])
        if abs((time.time() if now is None else now) - timestamp) > 300:
            return None
        expected = hmac.new(secret.encode(), str(timestamp).encode() + b"." + payload, hashlib.sha256).hexdigest()
        if not any(hmac.compare_digest(expected, candidate) for candidate in parts.get("v1", [])):
            return None
        event = json.loads(payload)
        invoice = event.get("data", {}).get("object", {})
        if (event.get("type") != "invoice.paid" or
                not event.get("livemode") or not invoice.get("livemode") or
                invoice.get("status") != "paid" or not invoice.get("paid") or
                invoice.get("amount_paid", 0) <= 0 or
                not invoice.get("subscription") or not invoice.get("customer") or
                not event.get("id")):
            return None
        return {"event_id": event["id"], "invoice_id": invoice.get("id"),
                "customer": invoice["customer"], "subscription": invoice["subscription"],
                "amount_paid": invoice["amount_paid"], "currency": invoice.get("currency")}
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
