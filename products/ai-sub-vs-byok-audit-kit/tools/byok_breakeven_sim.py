#!/usr/bin/env python3
"""
byok_breakeven_sim.py — Flat-Rate Subscription vs. BYOK Break-Even Simulator.

Calculates monthly cost and exact break-even turns/day across:
  - Flat-rate developer plans (Copilot Pro+, Cursor Pro/Ultra, Claude Pro/Max/Ultra)
  - Frontier BYOK (uncached vs. 90% prompt caching)
  - Two-Tier BYOK Routing (75% DeepSeek-V4 / Qwen3-Coder + 25% Frontier)

Usage:
  python tools/byok_breakeven_sim.py --turns-per-day 45 --avg-input-tokens 18000 --avg-output-tokens 1200 --cache-hit-rate 0.85 --days 22
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

# Reference late-2026 rates ($ / 1M tokens)
PROFILES = {
    "frontier_sonnet_byok": {"label": "Frontier BYOK (Sonnet 5.5)", "in": 3.00, "cache": 0.30, "out": 15.00},
    "frontier_flagship_byok": {"label": "Flagship BYOK (Fable 5.2)", "in": 8.00, "cache": 0.80, "out": 40.00},
    "budget_deepseek_v4": {"label": "Budget BYOK (DeepSeek V4 Pro)", "in": 0.28, "cache": 0.03, "out": 0.85},
    "budget_qwen3_coder": {"label": "Budget BYOK (Qwen3 Coder)", "in": 0.15, "cache": 0.02, "out": 0.60},
}

FLAT_PLANS = [
    ("Claude Pro / Cursor Pro ($20/mo)", 20.0),
    ("GitHub Copilot Pro+ ($39/mo)", 39.0),
    ("Claude Code Max ($100/mo)", 100.0),
    ("Claude Ultra / Cursor Ultra ($200/mo)", 200.0),
]


def cost_per_turn(in_tok: int, out_tok: int, cache_hit: float, rate: dict[str, Any]) -> float:
    cached_tok = in_tok * cache_hit
    fresh_tok = in_tok * (1.0 - cache_hit)
    return (fresh_tok * rate["in"] + cached_tok * rate["cache"] + out_tok * rate["out"]) / 1_000_000.0


def simulate(
    turns_per_day: int,
    avg_in: int,
    avg_out: int,
    cache_hit: float,
    days: int,
    cheap_share: float,
) -> dict[str, Any]:
    total_turns = turns_per_day * days
    results: dict[str, Any] = {}

    for key, rate in PROFILES.items():
        cpt_cached = cost_per_turn(avg_in, avg_out, cache_hit, rate)
        cpt_uncached = cost_per_turn(avg_in, avg_out, 0.0, rate)
        results[key] = {
            "label": rate["label"],
            "cost_per_turn_cached": round(cpt_cached, 5),
            "monthly_cached_usd": round(cpt_cached * total_turns, 2),
            "monthly_uncached_usd": round(cpt_uncached * total_turns, 2),
        }

    # Two-tier router: cheap_share on DeepSeek V4 Pro + (1 - cheap_share) on Sonnet 5.5
    c_cheap = cost_per_turn(avg_in, avg_out, cache_hit, PROFILES["budget_deepseek_v4"])
    c_front = cost_per_turn(avg_in, avg_out, cache_hit, PROFILES["frontier_sonnet_byok"])
    blended_cpt = cheap_share * c_cheap + (1.0 - cheap_share) * c_front
    results["two_tier_router"] = {
        "label": f"Two-Tier Router ({int(cheap_share*100)}% DeepSeek + {int((1-cheap_share)*100)}% Frontier)",
        "cost_per_turn_cached": round(blended_cpt, 5),
        "monthly_cached_usd": round(blended_cpt * total_turns, 2),
        "monthly_uncached_usd": round(
            (
                cheap_share * cost_per_turn(avg_in, avg_out, 0.0, PROFILES["budget_deepseek_v4"])
                + (1.0 - cheap_share) * cost_per_turn(avg_in, avg_out, 0.0, PROFILES["frontier_sonnet_byok"])
            )
            * total_turns,
            2,
        ),
    }

    # Break-even turns/day vs flat-rate plans using Frontier Cached & Two-Tier Router
    breakeven: list[dict[str, Any]] = []
    for plan_name, price in FLAT_PLANS:
        be_frontier = price / (c_front * days) if c_front > 0 else 0
        be_router = price / (blended_cpt * days) if blended_cpt > 0 else 0
        breakeven.append(
            {
                "plan": plan_name,
                "monthly_usd": price,
                "breakeven_turns_day_frontier_cached": round(be_frontier, 1),
                "breakeven_turns_day_two_tier": round(be_router, 1),
                "verdict_at_your_volume": (
                    "FLAT-RATE WINS (Subsidized)"
                    if (c_front * total_turns) > price
                    else "BYOK WINS (Cheaper)"
                ),
            }
        )

    return {
        "inputs": {
            "turns_per_day": turns_per_day,
            "avg_input_tokens": avg_in,
            "avg_output_tokens": avg_out,
            "cache_hit_rate": cache_hit,
            "working_days": days,
            "total_monthly_turns": total_turns,
            "two_tier_cheap_share": cheap_share,
        },
        "byok_scenarios": results,
        "flat_plan_breakeven": breakeven,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Simulate Flat-Rate AI Subscriptions vs. BYOK Break-Even.")
    p.add_argument("--turns-per-day", type=int, default=45)
    p.add_argument("--avg-input-tokens", type=int, default=18000)
    p.add_argument("--avg-output-tokens", type=int, default=1200)
    p.add_argument("--cache-hit-rate", type=float, default=0.85)
    p.add_argument("--days", type=int, default=22)
    p.add_argument("--cheap-share", type=float, default=0.75, help="Share routed to DeepSeek V4 in Two-Tier mode")
    p.add_argument("--json", action="store_true", dest="as_json")
    args = p.parse_args()

    out = simulate(
        args.turns_per_day,
        args.avg_input_tokens,
        args.avg_output_tokens,
        max(0.0, min(0.99, args.cache_hit_rate)),
        args.days,
        max(0.0, min(1.0, args.cheap_share)),
    )

    if args.as_json:
        print(json.dumps(out, indent=2))
        return 0

    inp = out["inputs"]
    print("=" * 78)
    print("  FLAT-RATE vs. BYOK BREAK-EVEN SIMULATOR")
    print("=" * 78)
    print(
        f"  Volume: {inp['turns_per_day']} turns/day x {inp['working_days']} days = "
        f"{inp['total_monthly_turns']} turns/mo | In: {inp['avg_input_tokens']:,} tok "
        f"({int(inp['cache_hit_rate']*100)}% cached) | Out: {inp['avg_output_tokens']:,} tok"
    )
    print("-" * 78)
    print(f"  {'BYOK Strategy':<44} {'Cached/mo':>11} {'Uncached/mo':>13}")
    print("-" * 78)
    for row in out["byok_scenarios"].values():
        print(f"  {row['label']:<44} ${row['monthly_cached_usd']:>10.2f} ${row['monthly_uncached_usd']:>12.2f}")
    print("-" * 78)
    print(f"  {'Flat-Rate Plan':<38} {'BE(Frontier)':>13} {'BE(2-Tier)':>11}  {'At Your Vol'}")
    print("-" * 78)
    for b in out["flat_plan_breakeven"]:
        print(
            f"  {b['plan']:<38} {b['breakeven_turns_day_frontier_cached']:>9.1f}/d "
            f"{b['breakeven_turns_day_two_tier']:>9.1f}/d  {b['verdict_at_your_volume']}"
        )
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
