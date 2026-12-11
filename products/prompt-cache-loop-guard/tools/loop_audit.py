#!/usr/bin/env python3
"""
loop_audit.py — Zero-dependency LLM API Trace & Prompt Cache FinOps Auditor.

Reads a JSONL log of LLM API calls and computes:
  1. Overall Prompt Cache Hit Rate (%)
  2. Estimated USD spent vs. USD wasted due to cache misses
  3. Stuck / runaway agent retry loops (same task_id + repeated tool_call or >N turns)

Usage:
    python tools/loop_audit.py practice-lab/sample_agent_logs.jsonl [--json] [--loop-threshold 3]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

# Representative late-2026 per-1M token pricing (USD)
MODEL_PRICING = {
    "claude-sonnet-4-5": {"input": 3.00, "cached_input": 0.30, "output": 15.00},
    "claude-opus-4-5": {"input": 15.00, "cached_input": 1.50, "output": 75.00},
    "gpt-5": {"input": 2.50, "cached_input": 0.25, "output": 10.00},
    "gpt-5-mini": {"input": 0.40, "cached_input": 0.04, "output": 1.60},
    "gemini-2.5-pro": {"input": 1.25, "cached_input": 0.125, "output": 10.00},
    "default": {"input": 3.00, "cached_input": 0.30, "output": 15.00},
}


def get_prices(model: str) -> Dict[str, float]:
    m = (model or "").lower()
    for key, val in MODEL_PRICING.items():
        if key != "default" and key in m:
            return val
    return MODEL_PRICING["default"]


def analyze_logs(path: Path, loop_threshold: int = 3) -> Dict[str, Any]:
    total_calls = 0
    total_input = 0
    total_cached = 0
    total_output = 0
    actual_cost = 0.0
    ideal_80pct_cache_cost = 0.0

    task_calls: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_no}: {exc}") from exc

            total_calls += 1
            model = rec.get("model", "default")
            prices = get_prices(model)

            inp = int(rec.get("input_tokens", 0))
            cached = min(int(rec.get("cached_input_tokens", 0)), inp)
            uncached = max(inp - cached, 0)
            out = int(rec.get("output_tokens", 0))

            total_input += inp
            total_cached += cached
            total_output += out

            call_cost = (
                (uncached / 1_000_000) * prices["input"]
                + (cached / 1_000_000) * prices["cached_input"]
                + (out / 1_000_000) * prices["output"]
            )
            actual_cost += call_cost

            # Baseline target: 80% of input tokens cached on multi-turn agent calls
            target_cached = max(cached, int(inp * 0.80))
            target_uncached = inp - target_cached
            ideal_cost = (
                (target_uncached / 1_000_000) * prices["input"]
                + (target_cached / 1_000_000) * prices["cached_input"]
                + (out / 1_000_000) * prices["output"]
            )
            ideal_80pct_cache_cost += ideal_cost

            task_id = str(rec.get("task_id", "unknown"))
            rec["_cost"] = call_cost
            task_calls[task_id].append(rec)

    cache_hit_rate = (total_cached / total_input * 100.0) if total_input else 0.0
    cache_waste_usd = max(actual_cost - ideal_80pct_cache_cost, 0.0)

    runaway_tasks = []
    for task_id, calls in task_calls.items():
        tool_counts = Counter(c.get("tool_call") for c in calls if c.get("tool_call"))
        repeated_tools = {t: cnt for t, cnt in tool_counts.items() if cnt >= loop_threshold}
        task_cost = sum(c["_cost"] for c in calls)
        if repeated_tools or len(calls) >= loop_threshold * 3:
            runaway_tasks.append(
                {
                    "task_id": task_id,
                    "turns": len(calls),
                    "cost_usd": round(task_cost, 4),
                    "repeated_tools": repeated_tools,
                }
            )

    return {
        "file": str(path),
        "total_calls": total_calls,
        "total_input_tokens": total_input,
        "total_cached_tokens": total_cached,
        "total_output_tokens": total_output,
        "cache_hit_rate_pct": round(cache_hit_rate, 2),
        "actual_cost_usd": round(actual_cost, 4),
        "ideal_80pct_cache_cost_usd": round(ideal_80pct_cache_cost, 4),
        "estimated_cache_waste_usd": round(cache_waste_usd, 4),
        "runaway_tasks": runaway_tasks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit LLM JSONL logs for prompt cache misses and runaway agent retry loops."
    )
    parser.add_argument("logfile", help="Path to JSONL API trace log")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument(
        "--loop-threshold",
        type=int,
        default=3,
        help="Flag tasks repeating the same tool call >= N times (default: 3)",
    )
    args = parser.parse_args()

    path = Path(args.logfile)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2

    report = analyze_logs(path, loop_threshold=args.loop_threshold)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("=== Agent Loop & Prompt Cache FinOps Report ===")
        print(f"Trace file:           {report['file']}")
        print(f"Total LLM calls:      {report['total_calls']}")
        print(f"Input tokens:         {report['total_input_tokens']:,}")
        print(f"Cached input tokens:  {report['total_cached_tokens']:,} ({report['cache_hit_rate_pct']}%)")
        print(f"Output tokens:        {report['total_output_tokens']:,}")
        print(f"Actual spend:         ${report['actual_cost_usd']:.4f}")
        print(f"Target @ 80% cache:   ${report['ideal_80pct_cache_cost_usd']:.4f}")
        print(f"Est. cache waste:     ${report['estimated_cache_waste_usd']:.4f}")
        print()
        if report["runaway_tasks"]:
            print(f"ALERT: {len(report['runaway_tasks'])} runaway / stuck agent task(s) detected:")
            for t in report["runaway_tasks"]:
                print(
                    f"  - task={t['task_id']} | turns={t['turns']} | cost=${t['cost_usd']:.4f} | repeated_tools={t['repeated_tools']}"
                )
        else:
            print("OK: No runaway agent loops detected.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
