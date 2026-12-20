#!/usr/bin/env python3
"""
quota_guard_wrapper.py — Local BYOK Spend Ledger & Circuit Breaker.

Logs BYOK coding-agent calls to a local JSONL ledger and trips a warning or hard
circuit breaker (exit code 2) before runaway loops exceed your daily/monthly cap.

Usage:
  python tools/quota_guard_wrapper.py --ledger practice-lab/demo_ledger.jsonl --daily-cap 8 --monthly-cap 60 \
      --log-call --model deepseek-v4-pro --input-tokens 25000 --cached-tokens 20000 --output-tokens 1800 --project my-saas
  python tools/quota_guard_wrapper.py --ledger practice-lab/demo_ledger.jsonl --daily-cap 8 --monthly-cap 60 --summary
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

MODEL_RATES = {
    "claude-fable-5-2": (8.00, 0.80, 40.00),
    "claude-sonnet-5-5": (3.00, 0.30, 15.00),
    "claude-haiku-5-5": (0.80, 0.08, 4.00),
    "gpt-6-2-astra": (10.00, 1.00, 45.00),
    "gpt-6-2-sol": (2.50, 0.25, 10.00),
    "deepseek-v4-pro": (0.28, 0.03, 0.85),
    "deepseek-v4-flash": (0.10, 0.01, 0.30),
    "qwen3-coder": (0.15, 0.02, 0.60),
    "gemini-3-8-flash": (1.50, 0.15, 7.50),
}


def compute_cost(model: str, in_tok: int, cached_tok: int, out_tok: int) -> float:
    in_r, cache_r, out_r = MODEL_RATES.get(model.lower(), (3.00, 0.30, 15.00))
    cached = min(in_tok, max(0, cached_tok))
    fresh = max(0, in_tok - cached)
    return (fresh * in_r + cached * cache_r + max(0, out_tok) * out_r) / 1_000_000.0


def read_ledger(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))
    return entries


def main() -> int:
    p = argparse.ArgumentParser(description="Local BYOK spend ledger and circuit breaker.")
    p.add_argument("--ledger", default="~/.ai-quota-ledger.jsonl", help="Path to local JSONL ledger")
    p.add_argument("--daily-cap", type=float, default=8.0, help="Hard daily spend cap in USD")
    p.add_argument("--monthly-cap", type=float, default=60.0, help="Hard monthly spend cap in USD")
    p.add_argument("--log-call", action="store_true", help="Append a new API call to the ledger")
    p.add_argument("--model", default="deepseek-v4-pro")
    p.add_argument("--input-tokens", type=int, default=0)
    p.add_argument("--cached-tokens", type=int, default=0)
    p.add_argument("--output-tokens", type=int, default=0)
    p.add_argument("--project", default="default")
    p.add_argument("--summary", action="store_true", help="Print daily/monthly spend summary")
    args = p.parse_args()

    ledger_path = Path(args.ledger).expanduser()
    now = dt.datetime.now(dt.timezone.utc)
    today_prefix = now.strftime("%Y-%m-%d")
    month_prefix = now.strftime("%Y-%m")

    if args.log_call:
        cost = compute_cost(args.model, args.input_tokens, args.cached_tokens, args.output_tokens)
        entry = {
            "ts": now.isoformat(),
            "project": args.project,
            "model": args.model,
            "input_tokens": args.input_tokens,
            "cached_tokens": args.cached_tokens,
            "output_tokens": args.output_tokens,
            "cost_usd": round(cost, 6),
        }
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
        print(f"[LOGGED] {args.project} | {args.model} | ${cost:.5f}")

    entries = read_ledger(ledger_path)
    daily_spend = sum(float(e.get("cost_usd", 0.0)) for e in entries if str(e.get("ts", "")).startswith(today_prefix))
    monthly_spend = sum(float(e.get("cost_usd", 0.0)) for e in entries if str(e.get("ts", "")).startswith(month_prefix))

    daily_pct = (daily_spend / args.daily_cap * 100.0) if args.daily_cap > 0 else 0.0
    monthly_pct = (monthly_spend / args.monthly_cap * 100.0) if args.monthly_cap > 0 else 0.0

    print(
        f"[QUOTA] Today: ${daily_spend:.4f} / ${args.daily_cap:.2f} ({daily_pct:.1f}%) | "
        f"Month: ${monthly_spend:.4f} / ${args.monthly_cap:.2f} ({monthly_pct:.1f}%)"
    )

    if daily_spend >= args.daily_cap or monthly_spend >= args.monthly_cap:
        print("[CIRCUIT BREAKER TRIPPED] Hard budget cap exceeded. Pause agent loop or switch to budget model.")
        return 2
    if daily_pct >= 80.0 or monthly_pct >= 80.0:
        print("[WARN] >=80% of budget cap consumed. Route non-critical turns to DeepSeek V4 / Qwen3 Coder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
