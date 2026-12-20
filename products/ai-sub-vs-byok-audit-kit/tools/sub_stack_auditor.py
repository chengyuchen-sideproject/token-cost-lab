#!/usr/bin/env python3
"""
sub_stack_auditor.py — Zero-dependency AI Dev Subscription vs. BYOK Auditor.

Reads your current monthly AI developer subscriptions (JSON) and recent usage
session logs (JSONL), calculates:
  1. Equivalent raw API value (at standard & cached-read rates)
  2. Subsidy Ratio per subscription (api_equiv_usd / monthly_cost_usd)
  3. Overlapping capability categories (ide, cli_agent, chat, api_credits)
  4. Actionable Keep / Downgrade / Cancel-to-BYOK recommendations

Usage:
  python tools/sub_stack_auditor.py --subs practice-lab/subscriptions.json --sessions practice-lab/sessions.jsonl
  python tools/sub_stack_auditor.py --subs practice-lab/subscriptions.json --sessions practice-lab/sessions.jsonl --json --fail-on-waste 60
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

# Late-2026 reference API pricing ($ per 1M tokens: input, cached_input, output)
MODEL_RATES_PER_M: dict[str, tuple[float, float, float]] = {
    "claude-fable-5-2": (8.00, 0.80, 40.00),
    "claude-sonnet-5-5": (3.00, 0.30, 15.00),
    "claude-haiku-5-5": (0.80, 0.08, 4.00),
    "gpt-6-2-astra": (10.00, 1.00, 45.00),
    "gpt-6-2-sol": (2.50, 0.25, 10.00),
    "gpt-6-luna": (0.40, 0.04, 1.60),
    "gemini-3-8-flash": (1.50, 0.15, 7.50),
    "deepseek-v4-pro": (0.28, 0.03, 0.85),
    "deepseek-v4-flash": (0.10, 0.01, 0.30),
    "qwen3-coder": (0.15, 0.02, 0.60),
}
DEFAULT_RATE = (3.00, 0.30, 15.00)


def calc_session_api_cost(session: dict[str, Any]) -> tuple[float, float]:
    """Return (cached_api_cost_usd, uncached_api_cost_usd) for a single session."""
    model = str(session.get("model", "claude-sonnet-5-5")).lower()
    in_rate, cache_rate, out_rate = MODEL_RATES_PER_M.get(model, DEFAULT_RATE)

    total_in = max(0, int(session.get("input_tokens", 0)))
    cached_in = min(total_in, max(0, int(session.get("cached_tokens", 0))))
    fresh_in = total_in - cached_in
    out_tok = max(0, int(session.get("output_tokens", 0)))

    cached_cost = (fresh_in * in_rate + cached_in * cache_rate + out_tok * out_rate) / 1_000_000.0
    uncached_cost = (total_in * in_rate + out_tok * out_rate) / 1_000_000.0
    return cached_cost, uncached_cost


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON at {path}:{lineno}: {exc}") from exc
    return rows


def audit_stack(subs: list[dict[str, Any]], sessions: list[dict[str, Any]]) -> dict[str, Any]:
    usage_by_tool: dict[str, dict[str, float]] = defaultdict(
        lambda: {"sessions": 0, "turns": 0, "cached_api_usd": 0.0, "uncached_api_usd": 0.0}
    )
    for s in sessions:
        tool = str(s.get("tool", "unknown")).strip()
        cached_c, uncached_c = calc_session_api_cost(s)
        bucket = usage_by_tool[tool]
        bucket["sessions"] += 1
        bucket["turns"] += int(s.get("turns", 1))
        bucket["cached_api_usd"] += cached_c
        bucket["uncached_api_usd"] += uncached_c

    categories: dict[str, list[str]] = defaultdict(list)
    tool_reports: list[dict[str, Any]] = []
    total_monthly_spend = 0.0
    total_api_equiv = 0.0
    estimated_monthly_waste = 0.0

    for sub in subs:
        tool_id = str(sub["id"])
        name = str(sub.get("name", tool_id))
        category = str(sub.get("category", "general"))
        billing = str(sub.get("billing", "flat_rate"))
        monthly_cost = float(sub.get("monthly_usd", 0.0))
        total_monthly_spend += monthly_cost
        categories[category].append(name)

        u = usage_by_tool.get(tool_id, {"sessions": 0, "turns": 0, "cached_api_usd": 0.0, "uncached_api_usd": 0.0})
        api_equiv = u["cached_api_usd"]
        total_api_equiv += api_equiv
        subsidy_ratio = (api_equiv / monthly_cost) if monthly_cost > 0 else 0.0

        if billing == "payg_byok":
            verdict = "KEEP_BYOK"
            reason = f"Pay-as-you-go usage (${monthly_cost:.2f}/mo); add two-tier routing if >$30/mo."
            waste = 0.0
        elif subsidy_ratio >= 1.5:
            verdict = "KEEP_SUBSIDIZED_WINNER"
            reason = f"High subsidy ({subsidy_ratio:.2f}x): extracting ${api_equiv:.2f} raw API value for ${monthly_cost:.2f}."
            waste = 0.0
        elif subsidy_ratio >= 0.85:
            verdict = "KEEP_BORDERLINE"
            reason = f"Near break-even ({subsidy_ratio:.2f}x). Monitor next 30 days."
            waste = 0.0
        elif u["sessions"] == 0:
            verdict = "CANCEL_IDLE_SEAT"
            reason = "0 sessions logged in period. Pure subscription creep."
            waste = monthly_cost
        else:
            verdict = "DOWNGRADE_OR_SWITCH_BYOK"
            savings = max(0.0, monthly_cost - api_equiv)
            reason = (
                f"Low utilization ({subsidy_ratio:.2f}x): paying ${monthly_cost:.2f} for "
                f"${api_equiv:.2f} of API value. Switch to BYOK to save ~${savings:.2f}/mo."
            )
            waste = savings

        estimated_monthly_waste += waste
        tool_reports.append(
            {
                "id": tool_id,
                "name": name,
                "category": category,
                "billing": billing,
                "monthly_usd": round(monthly_cost, 2),
                "sessions": int(u["sessions"]),
                "turns": int(u["turns"]),
                "api_equiv_cached_usd": round(api_equiv, 2),
                "api_equiv_uncached_usd": round(u["uncached_api_usd"], 2),
                "subsidy_ratio": round(subsidy_ratio, 2),
                "verdict": verdict,
                "estimated_waste_usd": round(waste, 2),
                "reason": reason,
            }
        )

    overlaps = {cat: names for cat, names in categories.items() if len(names) > 1}
    return {
        "total_monthly_spend_usd": round(total_monthly_spend, 2),
        "total_api_equiv_cached_usd": round(total_api_equiv, 2),
        "estimated_monthly_waste_usd": round(estimated_monthly_waste, 2),
        "projected_annual_savings_usd": round(estimated_monthly_waste * 12, 2),
        "category_overlaps": overlaps,
        "tools": tool_reports,
    }


def print_report(report: dict[str, Any]) -> None:
    print("=" * 78)
    print("  AI DEV SUBSCRIPTION vs. BYOK AUDIT REPORT")
    print("=" * 78)
    print(f"  Current Monthly Spend      : ${report['total_monthly_spend_usd']:>8.2f}/mo")
    print(f"  Equivalent Cached API Cost : ${report['total_api_equiv_cached_usd']:>8.2f}/mo")
    print(f"  Estimated Monthly Waste    : ${report['estimated_monthly_waste_usd']:>8.2f}/mo")
    print(f"  Projected Annual Savings   : ${report['projected_annual_savings_usd']:>8.2f}/yr")
    print("-" * 78)

    if report["category_overlaps"]:
        print("  [!] OVERLAPPING SEAT CATEGORIES DETECTED:")
        for cat, names in report["category_overlaps"].items():
            print(f"      - {cat}: {', '.join(names)}")
        print("-" * 78)

    print(f"  {'Tool':<24} {'Paid':>8} {'API Val':>9} {'Ratio':>7}  {'Verdict'}")
    print("-" * 78)
    for t in report["tools"]:
        print(
            f"  {t['name'][:24]:<24} ${t['monthly_usd']:>7.2f} ${t['api_equiv_cached_usd']:>8.2f} "
            f"{t['subsidy_ratio']:>6.2f}x  {t['verdict']}"
        )
        print(f"      -> {t['reason']}")
    print("=" * 78)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit AI developer subscriptions vs. BYOK API value.")
    parser.add_argument("--subs", required=True, help="Path to subscriptions.json")
    parser.add_argument("--sessions", required=True, help="Path to sessions.jsonl")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON report")
    parser.add_argument(
        "--fail-on-waste",
        type=float,
        default=None,
        help="Exit with code 2 if estimated monthly waste exceeds this USD threshold",
    )
    args = parser.parse_args()

    subs_data = json.loads(Path(args.subs).read_text(encoding="utf-8"))
    subs = subs_data["subscriptions"] if isinstance(subs_data, dict) else subs_data
    sessions = load_jsonl(Path(args.sessions))

    report = audit_stack(subs, sessions)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    if args.fail_on_waste is not None and report["estimated_monthly_waste_usd"] > args.fail_on_waste:
        if not args.as_json:
            print(
                f"\n[FAIL] Monthly waste ${report['estimated_monthly_waste_usd']:.2f} "
                f"exceeds threshold ${args.fail_on_waste:.2f}."
            )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
