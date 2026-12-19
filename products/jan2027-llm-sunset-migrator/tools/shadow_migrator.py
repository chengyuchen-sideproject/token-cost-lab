#!/usr/bin/env python3
"""
Zero-Downtime Shadow Migration Parity Harness (Zero Dependencies, Python 3.9+)
Validates JSON schema compliance, required fields, latency budgets, and cost savings
before cutting traffic over from retiring gpt-4o / gpt-4.1 / gemini-3.8-flash models.

Usage:
  python tools/shadow_migrator.py practice-lab/golden_evals.jsonl
"""

import argparse
import json
import sys
from pathlib import Path

# Reference late-2026 / Jan-2027 pricing (USD per 1M tokens: input, output)
PRICING_USD_PER_1M = {
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-6-luna": (0.20, 0.80),
    "gpt-6-2-sol": (1.75, 7.00),
    "claude-haiku-5-5": (0.80, 4.00),
    "claude-sonnet-5-5": (3.00, 15.00),
    "gemini-3.8-flash-jan2027": (1.50, 7.50),
    "gemini-3-5-flash-lite": (0.10, 0.40),
    "deepseek-v4-1-flash": (0.14, 0.28),
    "deepseek-v4-1-flash-offpeak": (0.07, 0.14),
}


def estimate_cost(model: str, in_tok: int, out_tok: int) -> float:
    in_r, out_r = PRICING_USD_PER_1M.get(model, (1.0, 4.0))
    return (in_tok / 1_000_000.0) * in_r + (out_tok / 1_000_000.0) * out_r


def validate_response(payload_str: str, required_keys: list[str]) -> tuple[bool, str]:
    try:
        obj = json.loads(payload_str)
    except json.JSONDecodeError as e:
        return False, f"Invalid JSON: {e}"
    if not isinstance(obj, dict):
        return False, "Root JSON must be an object"
    missing = [k for k in required_keys if k not in obj]
    if missing:
        return False, f"Missing keys: {', '.join(missing)}"
    return True, "OK"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate shadow migration eval logs before cutting over legacy LLM traffic.")
    parser.add_argument("eval_jsonl", help="Path to JSONL file with legacy vs candidate shadow outputs")
    parser.add_argument("--max-latency-ratio", type=float, default=1.35, help="Max allowed candidate/legacy latency ratio (default: 1.35)")
    args = parser.parse_args()

    path = Path(args.eval_jsonl)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2

    total = 0
    passed = 0
    legacy_cost_sum = 0.0
    cand_cost_sum = 0.0
    failures = []

    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        raw = raw.strip()
        if not raw:
            continue
        total += 1
        row = json.loads(raw)
        case_id = row.get("id", f"case-{lineno}")
        req_keys = row.get("required_keys", [])

        leg = row["legacy"]
        cand = row["candidate"]

        leg_cost = estimate_cost(leg["model"], leg["input_tokens"], leg["output_tokens"])
        cand_cost = estimate_cost(cand["model"], cand["input_tokens"], cand["output_tokens"])
        legacy_cost_sum += leg_cost
        cand_cost_sum += cand_cost

        ok_schema, msg_schema = validate_response(cand["output"], req_keys)
        lat_ratio = cand["latency_ms"] / max(1, leg["latency_ms"])
        ok_lat = lat_ratio <= args.max_latency_ratio

        if ok_schema and ok_lat:
            passed += 1
            status = "PASS"
        else:
            status = "FAIL"
            reasons = []
            if not ok_schema:
                reasons.append(msg_schema)
            if not ok_lat:
                reasons.append(f"Latency regression {lat_ratio:.2f}x > {args.max_latency_ratio:.2f}x")
            failures.append((case_id, "; ".join(reasons)))

        print(f" [{status}] {case_id:18s} | {leg['model']} -> {cand['model']} | lat {leg['latency_ms']}ms -> {cand['latency_ms']}ms | cost ${leg_cost:.5f} -> ${cand_cost:.5f}")

    pass_rate = (passed / total * 100.0) if total else 0.0
    cost_delta_pct = ((cand_cost_sum - legacy_cost_sum) / legacy_cost_sum * 100.0) if legacy_cost_sum else 0.0
    verdict = "GO FOR CUTOVER" if passed == total and total > 0 else "HOLD — FIX FAILURES FIRST"

    print("=" * 74)
    print(f" SHADOW PARITY VERDICT : {verdict}")
    print(f" Pass Rate             : {passed}/{total} ({pass_rate:.1f}%)")
    print(f" Total Eval Cost       : Legacy ${legacy_cost_sum:.5f} -> Candidate ${cand_cost_sum:.5f} ({cost_delta_pct:+.1f}%)")
    if failures:
        print(" Failures:")
        for cid, reason in failures:
            print(f"   - {cid}: {reason}")
    print("=" * 74)
    return 0 if passed == total and total > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
