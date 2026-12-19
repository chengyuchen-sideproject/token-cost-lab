#!/usr/bin/env python3
"""
Jan 12, 2027 Gemini 4 1.25x Cache-Write Break-Even & Off-Peak/Batch Savings Calculator
Zero dependencies (Python 3.9+)

Usage:
  python tools/cache_write_breakeven.py --prefix-tokens 25000 --hits-per-5min 3 --input-rate 2.00
"""

import argparse
import math


def compute_cache_economics(
    prefix_tokens: int,
    hits_per_window: int,
    ttl_minutes: float,
    input_rate_per_1m: float,
    write_multiplier: float,
    read_multiplier: float,
    storage_per_1m_per_hr: float,
) -> dict:
    # Enforce Jan 12, 2027 minimum 5-minute TTL billing rule
    billed_ttl_min = max(5.0, ttl_minutes)
    tokens_m = prefix_tokens / 1_000_000.0

    # Total calls in one window = 1 write call + N subsequent cache-read calls
    total_calls = 1 + max(0, hits_per_window)
    uncached_cost = total_calls * tokens_m * input_rate_per_1m

    write_cost = tokens_m * input_rate_per_1m * write_multiplier
    read_cost = max(0, hits_per_window) * tokens_m * input_rate_per_1m * read_multiplier
    storage_cost = tokens_m * storage_per_1m_per_hr * (billed_ttl_min / 60.0)
    cached_total = write_cost + read_cost + storage_cost

    # Break-even N hits where: write + N*read + storage < (1 + N)*base
    # (write - base) + storage < N * (base - read)
    base_unit = tokens_m * input_rate_per_1m
    write_premium = write_cost - base_unit
    per_hit_saving = base_unit * (1.0 - read_multiplier)
    breakeven_hits = math.ceil((write_premium + storage_cost) / per_hit_saving) if per_hit_saving > 0 else 999999

    savings_usd = uncached_cost - cached_total
    savings_pct = (savings_usd / uncached_cost * 100.0) if uncached_cost > 0 else 0.0

    return {
        "billed_ttl_min": billed_ttl_min,
        "total_calls": total_calls,
        "uncached_cost": uncached_cost,
        "cached_total": cached_total,
        "write_cost": write_cost,
        "read_cost": read_cost,
        "storage_cost": storage_cost,
        "savings_usd": savings_usd,
        "savings_pct": savings_pct,
        "breakeven_hits": breakeven_hits,
        "verdict": "PROFITABLE" if savings_usd > 0 else "LOSING_MONEY",
    }


def main() -> None:
    p = argparse.ArgumentParser(
        description="Calculate break-even hits for Jan 12, 2027 1.25x Prompt Cache writes + 50% Batch/Off-Peak savings."
    )
    p.add_argument("--prefix-tokens", type=int, default=25000, help="Shared prefix size in tokens (default: 25000)")
    p.add_argument("--hits-per-5min", type=int, default=3, help="Subsequent cache hits inside one TTL window (default: 3)")
    p.add_argument("--ttl-min", type=float, default=5.0, help="Cache TTL in minutes (min billed: 5.0)")
    p.add_argument("--input-rate", type=float, default=1.50, help="Base input price USD per 1M tokens (default: 1.50)")
    p.add_argument("--write-mult", type=float, default=1.25, help="Cache write multiplier (Jan 12 Gemini 4 = 1.25)")
    p.add_argument("--read-mult", type=float, default=0.05, help="Cache read multiplier (Gemini 4 = 0.05; Anthropic = 0.10)")
    p.add_argument("--storage-hr", type=float, default=1.00, help="Cache storage USD per 1M tokens/hr (Jan 1 = 1.00)")
    p.add_argument("--windows-per-month", type=int, default=2000, help="Cache windows per month for monthly projection (default: 2000)")
    args = p.parse_args()

    r = compute_cache_economics(
        prefix_tokens=args.prefix_tokens,
        hits_per_window=args.hits_per_5min,
        ttl_minutes=args.ttl_min,
        input_rate_per_1m=args.input_rate,
        write_multiplier=args.write_mult,
        read_multiplier=args.read_mult,
        storage_per_1m_per_hr=args.storage_hr,
    )

    monthly_uncached = r["uncached_cost"] * args.windows_per_month
    monthly_cached = r["cached_total"] * args.windows_per_month
    monthly_batch_50 = monthly_uncached * 0.50

    print("=" * 68)
    print(" JAN 12, 2027 CACHE-WRITE (1.25x) BREAK-EVEN & SAVINGS REPORT")
    print("=" * 68)
    print(f" Prefix Tokens        : {args.prefix_tokens:,}")
    print(f" Base Input Rate      : ${args.input_rate:.2f} / 1M | Write: {args.write_mult:.2f}x | Read: {args.read_mult:.2f}x")
    print(f" Billed TTL Window    : {r['billed_ttl_min']:.1f} min (Storage: ${args.storage_hr:.2f} / 1M / hr)")
    print(f" Reuse Pattern        : 1 write + {args.hits_per_5min} subsequent hit(s) = {r['total_calls']} total calls")
    print("-" * 68)
    print(f" Uncached Window Cost : ${r['uncached_cost']:.6f}")
    print(f" Cached Window Cost   : ${r['cached_total']:.6f}  (write=${r['write_cost']:.6f}, read=${r['read_cost']:.6f}, storage=${r['storage_cost']:.6f})")
    print(f" Break-Even Threshold : >= {r['breakeven_hits']} subsequent hit(s) inside one {r['billed_ttl_min']:.0f}-min window")
    print(f" Verdict              : [{r['verdict']}] Net delta = ${r['savings_usd']:+.6f} ({r['savings_pct']:+.1f}%)")
    print("-" * 68)
    print(f" Monthly Projection ({args.windows_per_month:,} windows/mo):")
    print(f"   1. Standard Uncached          : ${monthly_uncached:,.2f} / mo")
    print(f"   2. With 1.25x Cache Writes    : ${monthly_cached:,.2f} / mo")
    print(f"   3. Async Batch / Off-Peak 50% : ${monthly_batch_50:,.2f} / mo (for non-realtime jobs)")
    print("=" * 68)

    if r["verdict"] == "LOSING_MONEY":
        print(" [TIP] Do NOT enable explicit cache writes on single-turn or low-reuse routes!")
        print("       Either batch requests into the same 5-min window or skip caching completely.")


if __name__ == "__main__":
    main()
