#!/usr/bin/env python3
"""
Cost-Per-Task & 272K Context Cliff Guard CLI (Zero External Dependencies).

Reads JSONL agent trace logs and reports:
  - Per-task total spend (including cached input discount & 272K cliff multiplier)
  - Any request crossing the long-context cliff threshold (default: 272,000 tokens)
  - High output-verbosity tasks where output tokens drive disproportionate cost
  - Optional CI gate exit code (1) on budget or cliff violations

Expected JSONL fields per line:
  task_id, model, input_tokens, cached_input_tokens (optional), output_tokens
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

# Late-2026 reference pricing (USD per 1M tokens)
MODEL_PRICING: dict[str, dict[str, float]] = {
    "flagship-astra": {"in": 10.0, "cached_in": 1.0, "out": 45.0, "cliff_tokens": 272_000, "cliff_mult": 2.0},
    "claude-5-opus": {"in": 8.0, "cached_in": 0.8, "out": 40.0, "cliff_tokens": 200_000, "cliff_mult": 2.0},
    "claude-5-sonnet": {"in": 3.0, "cached_in": 0.3, "out": 15.0, "cliff_tokens": 200_000, "cliff_mult": 2.0},
    "gemini-4-neon": {"in": 2.0, "cached_in": 0.2, "out": 10.0, "cliff_tokens": 272_000, "cliff_mult": 2.0},
    "gemini-flash": {"in": 0.75, "cached_in": 0.075, "out": 3.75, "cliff_tokens": 272_000, "cliff_mult": 2.0},
    "deepseek-flash": {"in": 0.20, "cached_in": 0.02, "out": 0.80, "cliff_tokens": 272_000, "cliff_mult": 1.5},
}
DEFAULT_PRICING = {"in": 3.0, "cached_in": 0.3, "out": 15.0, "cliff_tokens": 272_000, "cliff_mult": 2.0}


def score_turn(row: dict[str, Any], cliff_override: int | None = None) -> dict[str, Any]:
    model = str(row.get("model", "default")).lower()
    pricing = MODEL_PRICING.get(model, DEFAULT_PRICING)

    total_in = int(row.get("input_tokens", 0))
    cached_in = min(int(row.get("cached_input_tokens", 0)), total_in)
    uncached_in = max(total_in - cached_in, 0)
    out_tok = int(row.get("output_tokens", 0))

    cliff_limit = cliff_override if cliff_override is not None else int(pricing["cliff_tokens"])
    hit_cliff = total_in > cliff_limit
    mult = float(pricing["cliff_mult"]) if hit_cliff else 1.0

    in_cost = ((uncached_in * pricing["in"]) + (cached_in * pricing["cached_in"])) / 1_000_000.0 * mult
    out_cost = (out_tok * pricing["out"]) / 1_000_000.0 * mult

    return {
        "task_id": str(row.get("task_id", "unknown")),
        "model": model,
        "input_tokens": total_in,
        "cached_input_tokens": cached_in,
        "output_tokens": out_tok,
        "hit_cliff": hit_cliff,
        "cliff_limit": cliff_limit,
        "input_cost": in_cost,
        "output_cost": out_cost,
        "total_cost": in_cost + out_cost,
    }


def analyze_file(path: Path, cliff_override: int | None = None) -> dict[str, Any]:
    tasks: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "turns": 0,
            "input_tokens": 0,
            "cached_input_tokens": 0,
            "output_tokens": 0,
            "cliff_hits": 0,
            "input_cost": 0.0,
            "output_cost": 0.0,
            "total_cost": 0.0,
        }
    )

    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        raw = raw.strip()
        if not raw:
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"[ERR] Invalid JSON on line {line_no}: {exc}")
        t = score_turn(row, cliff_override=cliff_override)
        agg = tasks[t["task_id"]]
        agg["turns"] += 1
        agg["input_tokens"] += t["input_tokens"]
        agg["cached_input_tokens"] += t["cached_input_tokens"]
        agg["output_tokens"] += t["output_tokens"]
        agg["cliff_hits"] += 1 if t["hit_cliff"] else 0
        agg["input_cost"] += t["input_cost"]
        agg["output_cost"] += t["output_cost"]
        agg["total_cost"] += t["total_cost"]

    total_spend = sum(v["total_cost"] for v in tasks.values())
    total_cliffs = sum(v["cliff_hits"] for v in tasks.values())
    avg_cost = total_spend / len(tasks) if tasks else 0.0
    return {
        "file": str(path),
        "task_count": len(tasks),
        "total_spend_usd": round(total_spend, 4),
        "avg_cost_per_task_usd": round(avg_cost, 4),
        "total_cliff_hits": total_cliffs,
        "tasks": dict(tasks),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit AI Coding Agent Cost-Per-Task & 272K Context Cliffs.")
    parser.add_argument("trace_file", type=Path, help="Path to JSONL agent trace file")
    parser.add_argument("--cliff-tokens", type=int, default=None, help="Override context cliff threshold")
    parser.add_argument("--max-cost-per-task", type=float, default=None, help="CI gate: fail if any task exceeds USD")
    parser.add_argument("--fail-on-cliff", action="store_true", help="CI gate: fail if any turn crosses context cliff")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    args = parser.parse_args()

    if not args.trace_file.exists():
        raise SystemExit(f"[ERR] File not found: {args.trace_file}")

    report = analyze_file(args.trace_file, cliff_override=args.cliff_tokens)
    violations: list[str] = []

    for tid, stats in report["tasks"].items():
        if args.max_cost_per_task is not None and stats["total_cost"] > args.max_cost_per_task:
            violations.append(f"Task '{tid}' cost ${stats['total_cost']:.4f} > limit ${args.max_cost_per_task:.2f}")
        if args.fail_on_cliff and stats["cliff_hits"] > 0:
            violations.append(f"Task '{tid}' crossed context cliff {stats['cliff_hits']} time(s)")

    report["violations"] = violations

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"=== Cost-Per-Task & 272K Cliff Guard Report ({report['file']}) ===")
        print(
            f"Tasks: {report['task_count']} | Total Spend: ${report['total_spend_usd']:.4f} "
            f"| Avg/Task: ${report['avg_cost_per_task_usd']:.4f} | Cliff Hits: {report['total_cliff_hits']}\n"
        )
        print(f"{'TASK ID':<24} {'TURNS':>5} {'CACHE%':>7} {'OUT_COST%':>10} {'CLIFFS':>6} {'TOTAL($)':>10}")
        print("-" * 68)
        for tid, s in sorted(report["tasks"].items(), key=lambda kv: kv[1]["total_cost"], reverse=True):
            cache_pct = (s["cached_input_tokens"] / s["input_tokens"] * 100.0) if s["input_tokens"] else 0.0
            out_share = (s["output_cost"] / s["total_cost"] * 100.0) if s["total_cost"] else 0.0
            print(
                f"{tid:<24} {s['turns']:>5} {cache_pct:>6.1f}% {out_share:>9.1f}% "
                f"{s['cliff_hits']:>6} ${s['total_cost']:>9.4f}"
            )
        if violations:
            print("\n[FAIL] CI Gate Violations:")
            for v in violations:
                print(f"  - {v}")

    if violations:
        sys.exit(1)


if __name__ == "__main__":
    main()
