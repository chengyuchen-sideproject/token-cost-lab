#!/usr/bin/env python3
"""Practice Lab: Typical AI-generated 'looks done' checkout script with silent bugs."""

import json
import sys


def calculate_total(raw_payload: str) -> dict:
    data = json.loads(raw_payload)
    subtotal = sum(item["price"] * item.get("qty", 1) for item in data["items"])
    discount = data.get("discount_pct", 0)
    # Bug 1: allows negative quantities & >100% discounts -> negative totals!
    # Bug 2: float precision drift (0.1 + 0.2 != 0.3)
    # Bug 3: crashes with unhandled traceback on empty/malformed payload
    total = round(subtotal * (1 - discount / 100), 2)
    return {"ok": True, "subtotal": str(subtotal), "total": str(total)}


if __name__ == "__main__":
    print(json.dumps(calculate_total(sys.stdin.read())))
