#!/usr/bin/env python3
"""
Multi-Agent Budget & Turn Circuit Breaker
Audits JSONL spend telemetry from concurrent coding agents and exits with code 2
if any single agent or the combined swarm exceeds hard dollar or turn ceilings.
Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


def evaluate_budget(
    log_path: Path,
    max_usd_per_agent: float,
    max_turns: int,
    max_total_usd: float,
) -> tuple[dict[str, dict[str, Any]], float, list[str]]:
    stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"turns": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    )

    for line_no, raw in enumerate(log_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_no}: {exc}") from exc

        agent = str(rec.get("agent", "unknown")).strip() or "unknown"
        st = stats[agent]
        st["turns"] += 1
        st["input_tokens"] += int(rec.get("input_tokens", 0))
        st["output_tokens"] += int(rec.get("output_tokens", 0))
        st["cost_usd"] += float(rec.get("cost_usd", 0.0))

    total_usd = sum(s["cost_usd"] for s in stats.values())
    breaches: list[str] = []

    for agent, st in sorted(stats.items()):
        if st["cost_usd"] > max_usd_per_agent:
            breaches.append(
                f"AGENT_USD_CAP: {agent} spent ${st['cost_usd']:.2f} > limit ${max_usd_per_agent:.2f}"
            )
        if st["turns"] > max_turns:
            breaches.append(
                f"AGENT_TURN_CAP: {agent} ran {st['turns']} turns > limit {max_turns}"
            )

    if total_usd > max_total_usd:
        breaches.append(
            f"SWARM_TOTAL_CAP: combined spend ${total_usd:.2f} > limit ${max_total_usd:.2f}"
        )

    return dict(stats), total_usd, breaches


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Multi-Agent Budget & Turn Circuit Breaker")
    parser.add_argument("--log", required=True, help="Path to multi-agent JSONL usage log")
    parser.add_argument("--max-usd-per-agent", type=float, default=3.0, help="Hard USD cap per agent")
    parser.add_argument("--max-turns", type=int, default=12, help="Hard turn limit per agent")
    parser.add_argument("--max-total-usd", type=float, default=10.0, help="Hard total swarm USD cap")
    args = parser.parse_args(argv)

    stats, total_usd, breaches = evaluate_budget(
        Path(args.log),
        args.max_usd_per_agent,
        args.max_turns,
        args.max_total_usd,
    )

    print(f"{'AGENT':<18} {'TURNS':>6} {'IN TOKENS':>12} {'OUT TOKENS':>12} {'COST (USD)':>11}")
    print("-" * 64)
    for agent, st in sorted(stats.items()):
        print(
            f"{agent:<18} {st['turns']:>6} {st['input_tokens']:>12,} "
            f"{st['output_tokens']:>12,} ${st['cost_usd']:>10.2f}"
        )
    print("-" * 64)
    print(f"{'TOTAL':<18} {'':>6} {'':>12} {'':>12} ${total_usd:>10.2f}")

    if breaches:
        print("\nCIRCUIT BREAKER TRIPPED:")
        for b in breaches:
            print(f"  [STOP] {b}")
        return 2

    print("\nOK: All parallel agents are within dollar and turn limits.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
