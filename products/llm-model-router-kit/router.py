#!/usr/bin/env python3
"""
LLM Multi-Model Router & Reasoning Tax Guard (Zero-Dependency Python 3.9+)
Routes tasks dynamically across Tier 1 (Flash), Tier 2 (Workhorse), and Tier 3 (Frontier)
with strict reasoning-token caps and per-task budget circuit breakers.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "routing_rules.json"


@dataclass
class RouteDecision:
    tier: str
    tier_label: str
    provider: str
    model: str
    complexity_score: int
    max_reasoning_tokens: int
    estimated_cost_usd: float
    budget_ok: bool
    reasons: List[str]
    fallback_chain: List[Dict[str, Any]]


def load_rules(path: Path = DEFAULT_RULES_PATH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def estimate_tokens(text: str) -> int:
    # Fast heuristic: ~4 chars per token for English/code, conservative for mixed CJK
    return max(1, int(len(text) / 3.5))


def estimate_cost_usd(
    model_cfg: Dict[str, Any],
    input_tokens: int,
    output_tokens: int,
    reasoning_tokens: int = 0,
) -> float:
    in_cost = (input_tokens / 1_000_000) * model_cfg["input_per_1m"]
    billed_out = output_tokens + int(reasoning_tokens * model_cfg.get("reasoning_multiplier", 1.0))
    out_cost = (billed_out / 1_000_000) * model_cfg["output_per_1m"]
    return round(in_cost + out_cost, 6)


def score_task(
    prompt: str,
    rules: Dict[str, Any],
    files_touched: int = 1,
    retry_count: int = 0,
    expected_output_tokens: int = 400,
) -> tuple[int, List[str]]:
    lower = prompt.lower()
    score = 0
    reasons: List[str] = []

    scoring = rules["scoring"]
    t1_hits = [kw for kw in scoring["tier1_keywords"] if kw in lower]
    t3_hits = [kw for kw in scoring["tier3_keywords"] if kw in lower]

    if t1_hits and not t3_hits and files_touched <= 1 and retry_count == 0:
        score -= 2
        reasons.append(f"routine_keywords({','.join(t1_hits[:3])})")

    if t3_hits:
        score += 5
        reasons.append(f"hard_keywords({','.join(t3_hits[:3])})")

    in_tokens = estimate_tokens(prompt)
    if in_tokens > 4000:
        score += 3
        reasons.append(f"large_prompt(~{in_tokens}_tok)")
    elif in_tokens > 1000:
        score += 1
        reasons.append(f"medium_prompt(~{in_tokens}_tok)")

    if files_touched >= 5:
        score += 3
        reasons.append(f"multi_file_scope({files_touched}_files)")
    elif files_touched >= 2:
        score += 1
        reasons.append(f"multi_file_scope({files_touched}_files)")

    if retry_count >= 2:
        score += 4
        reasons.append(f"escalation_after_{retry_count}_retries")
    elif retry_count == 1:
        score += 2
        reasons.append("retry_escalation(1)")

    if expected_output_tokens >= 2000:
        score += 2
        reasons.append(f"heavy_output({expected_output_tokens}_tok)")

    return score, reasons or ["standard_task"]


def route_task(
    prompt: str,
    files_touched: int = 1,
    retry_count: int = 0,
    expected_output_tokens: int = 400,
    budget_usd: Optional[float] = None,
    rules_path: Path = DEFAULT_RULES_PATH,
) -> RouteDecision:
    rules = load_rules(rules_path)
    budget = budget_usd if budget_usd is not None else rules["default_task_budget_usd"]
    score, reasons = score_task(
        prompt=prompt,
        rules=rules,
        files_touched=files_touched,
        retry_count=retry_count,
        expected_output_tokens=expected_output_tokens,
    )

    t2_th = rules["scoring"]["tier2_threshold"]
    t3_th = rules["scoring"]["tier3_threshold"]

    if score >= t3_th:
        tier_key = "tier3_frontier"
    elif score >= t2_th:
        tier_key = "tier2_workhorse"
    else:
        tier_key = "tier1_flash"

    tier_order = ["tier3_frontier", "tier2_workhorse", "tier1_flash"]
    start_idx = tier_order.index(tier_key)

    in_tokens = estimate_tokens(prompt)
    chosen_tier_key = tier_key
    chosen_model = rules["tiers"][tier_key]["models"][0]
    chosen_reasoning_cap = chosen_model["max_reasoning_tokens"]
    est_cost = estimate_cost_usd(
        chosen_model,
        input_tokens=in_tokens,
        output_tokens=expected_output_tokens,
        reasoning_tokens=chosen_reasoning_cap,
    )

    # Budget circuit breaker: downgrade tier automatically if estimated worst-case exceeds budget
    if est_cost > budget:
        reasons.append(f"budget_downgrade(${est_cost:.4f}>${budget:.4f})")
        for fallback_tier in tier_order[start_idx + 1 :]:
            cand = rules["tiers"][fallback_tier]["models"][0]
            cand_cap = cand["max_reasoning_tokens"]
            cand_cost = estimate_cost_usd(cand, in_tokens, expected_output_tokens, cand_cap)
            chosen_tier_key = fallback_tier
            chosen_model = cand
            chosen_reasoning_cap = cand_cap
            est_cost = cand_cost
            if est_cost <= budget:
                break

    tier_cfg = rules["tiers"][chosen_tier_key]
    fallback_chain = tier_cfg["models"][1:] + rules["tiers"]["tier1_flash"]["models"]

    return RouteDecision(
        tier=chosen_tier_key,
        tier_label=tier_cfg["label"],
        provider=chosen_model["provider"],
        model=chosen_model["model"],
        complexity_score=score,
        max_reasoning_tokens=chosen_reasoning_cap,
        estimated_cost_usd=est_cost,
        budget_ok=est_cost <= budget,
        reasons=reasons,
        fallback_chain=fallback_chain,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Route an LLM task across 3 cost tiers with reasoning caps.")
    parser.add_argument("--prompt", required=True, help="Task prompt or description")
    parser.add_argument("--files", type=int, default=1, help="Number of files in scope")
    parser.add_argument("--retries", type=int, default=0, help="Number of previous failed attempts")
    parser.add_argument("--expected-out", type=int, default=400, help="Expected visible output tokens")
    parser.add_argument("--budget", type=float, default=None, help="Max USD budget for this task")
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES_PATH, help="Path to routing_rules.json")
    args = parser.parse_args()

    decision = route_task(
        prompt=args.prompt,
        files_touched=args.files,
        retry_count=args.retries,
        expected_output_tokens=args.expected_out,
        budget_usd=args.budget,
        rules_path=args.rules,
    )
    print(json.dumps(asdict(decision), indent=2))


if __name__ == "__main__":
    main()
