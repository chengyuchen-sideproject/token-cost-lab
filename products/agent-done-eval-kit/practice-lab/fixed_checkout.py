#!/usr/bin/env python3
"""Practice Lab: Fixed checkout calculator that passes all behavioral + adversarial evals."""

from __future__ import annotations

import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def calculate_total(raw_payload: str) -> dict:
    if not raw_payload or not raw_payload.strip():
        return {"ok": False, "error": "empty_payload"}
    if len(raw_payload) > 10_000:
        return {"ok": False, "error": "payload_too_large"}

    try:
        data = json.loads(raw_payload)
    except json.JSONDecodeError:
        return {"ok": False, "error": "invalid_json"}

    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        return {"ok": False, "error": "invalid_schema"}

    subtotal = Decimal("0.00")
    for item in data["items"]:
        if not isinstance(item, dict):
            return {"ok": False, "error": "invalid_item"}
        try:
            price = Decimal(str(item.get("price")))
            qty = int(item.get("qty", 1))
        except (InvalidOperation, ValueError, TypeError):
            return {"ok": False, "error": "invalid_number"}
        if price < 0 or qty <= 0 or qty > 1000:
            return {"ok": False, "error": "out_of_range"}
        subtotal += price * qty

    discount_pct = Decimal(str(data.get("discount_pct", 0)))
    if discount_pct < 0 or discount_pct > 90:
        return {"ok": False, "error": "invalid_discount"}

    total = (subtotal * (Decimal("100") - discount_pct) / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return {"ok": True, "subtotal": str(subtotal.quantize(Decimal("0.01"))), "total": str(total)}


if __name__ == "__main__":
    payload = sys.stdin.read()
    result = calculate_total(payload)
    print(json.dumps(result))
    raise SystemExit(0 if result["ok"] else 2)
