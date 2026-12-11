#!/usr/bin/env python3
"""
Reasoning Token Tax Auditor (Zero-Dependency Python 3.9+)
Parses JSONL API usage logs (OpenAI, Anthropic, Gemini, OpenRouter formats)
and flags hidden reasoning/thinking token multipliers + potential 3-tier routing savings.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List


def extract_usage(record: Dict[str, Any]) -> Dict[str, Any]:
    usage = record.get("usage", record)
    input_tok = int(usage.get("input_tokens") or usage.get("prompt_tokens") or 0)
    visible_out = int(usage.get("visible_output_tokens") or usage.get("output_tokens") or usage.get("completion_tokens") or 0)

    # Support OpenAI completion_tokens_details, Anthropic thinking_tokens, Gemini thoughts_token_count
    reasoning_tok = int(
        usage.get("reasoning_tokens")
        or usage.get("thinking_tokens")
        or usage.get("thoughts_token_count")
        or usage.get("completion_tokens_details", {}).get("reasoning_tokens", 0)
        or 0
    )

    # If provider bundled reasoning into total completion_tokens, separate visible vs hidden
    if "visible_output_tokens" not in usage and reasoning_tok > 0 and visible_out > reasoning_tok:
        visible_out = visible_out - reasoning_tok

    in_rate = float(record.get("input_per_1m", 3.0))
    out_rate = float(record.get("output_per_1m", 15.0))
    total_billed_out = visible_out + reasoning_tok

    actual_cost = (input_tok / 1_000_000) * in_rate + (total_billed_out / 1_000_000) * out_rate
    reasoning_cost = (reasoning_tok / 1_000_000) * out_rate
    tax_ratio = (reasoning_tok / max(1, visible_out))

    return {
        "model": record.get("model", "unknown"),
        "task_type": record.get("task_type", "general"),
        "input_tokens": input_tok,
        "visible_output_tokens": visible_out,
        "reasoning_tokens": reasoning_tok,
        "reasoning_to_visible_ratio": round(tax_ratio, 2),
        "actual_cost_usd": round(actual_cost, 6),
        "reasoning_tax_usd": round(reasoning_cost, 6),
    }


def audit_jsonl(log_path: Path, flash_in_rate: float = 0.10, flash_out_rate: float = 0.40) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(extract_usage(json.loads(line)))

    total_actual = sum(r["actual_cost_usd"] for r in rows)
    total_tax = sum(r["reasoning_tax_usd"] for r in rows)
    high_tax_calls = [r for r in rows if r["reasoning_to_visible_ratio"] >= 4.0]

    # Simulate routing routine tasks (visible_out <= 300 or task_type in routine set) to Tier 1 Flash
    routine_types = {"lint_fix", "json_extraction", "classification", "log_summary", "translation"}
    simulated_total = 0.0
    rerouted_count = 0
    for r in rows:
        if r["task_type"] in routine_types or (r["visible_output_tokens"] <= 150 and r["reasoning_to_visible_ratio"] >= 4.0):
            flash_cost = (r["input_tokens"] / 1_000_000) * flash_in_rate + (r["visible_output_tokens"] / 1_000_000) * flash_out_rate
            simulated_total += flash_cost
            rerouted_count += 1
        else:
            simulated_total += r["actual_cost_usd"]

    savings_usd = max(0.0, total_actual - simulated_total)
    savings_pct = (savings_usd / total_actual * 100.0) if total_actual > 0 else 0.0

    return {
        "calls_audited": len(rows),
        "total_actual_cost_usd": round(total_actual, 4),
        "hidden_reasoning_tax_usd": round(total_tax, 4),
        "reasoning_tax_share_pct": round((total_tax / total_actual * 100.0) if total_actual else 0.0, 1),
        "high_tax_alerts_4x_plus": len(high_tax_calls),
        "reroutable_to_tier1_calls": rerouted_count,
        "projected_routed_cost_usd": round(simulated_total, 4),
        "projected_savings_usd": round(savings_usd, 4),
        "projected_savings_pct": round(savings_pct, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit hidden reasoning token tax from JSONL API logs.")
    parser.add_argument("log_file", type=Path, help="Path to JSONL usage log")
    args = parser.parse_args()
    report = audit_jsonl(args.log_file)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
