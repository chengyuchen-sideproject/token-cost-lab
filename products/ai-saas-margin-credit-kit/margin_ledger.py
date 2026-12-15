#!/usr/bin/env python3
"""
AI SaaS Margin & Credit Metering Kit (v1.0)
Zero-dependency per-user cost ledger, credit wallet, fair-use circuit breaker,
and unit-economics margin simulator (including Dec 2026 tool/container/geo taxes
and Jan 2027 promo-cliff stress testing).

Usage:
  python margin_ledger.py --simulate
  python margin_ledger.py --cliff-test
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ModelPricing:
    """Per-1M token rates + auxiliary agent/tool costs (USD)."""
    name: str
    input_per_1m: float
    cached_input_per_1m: float
    output_per_1m: float
    reasoning_per_1m: float = 0.0
    web_search_per_1k_calls: float = 0.0
    container_per_20min: float = 0.0
    geo_multiplier: float = 1.0  # e.g., 1.1x for strict US-only residency


# Late-2026 reference pricing catalog (USD)
PRICING_CATALOG: Dict[str, ModelPricing] = {
    "gpt-6.2-astra": ModelPricing(
        name="GPT-6.2 Astra",
        input_per_1m=8.00,
        cached_input_per_1m=0.40,
        output_per_1m=40.00,
        reasoning_per_1m=40.00,
        web_search_per_1k_calls=25.00,
        container_per_20min=0.12,
    ),
    "gpt-6.2-sol": ModelPricing(
        name="GPT-6.2 Sol",
        input_per_1m=2.00,
        cached_input_per_1m=0.10,
        output_per_1m=10.00,
        reasoning_per_1m=10.00,
        web_search_per_1k_calls=10.00,
        container_per_20min=0.06,
    ),
    "gpt-6-luna": ModelPricing(
        name="GPT-6 Luna",
        input_per_1m=0.10,
        cached_input_per_1m=0.01,
        output_per_1m=0.50,
    ),
    "claude-sonnet-5.5": ModelPricing(
        name="Claude Sonnet 5.5",
        input_per_1m=2.00,
        cached_input_per_1m=0.20,
        output_per_1m=10.00,
        reasoning_per_1m=10.00,
    ),
    "claude-sonnet-5.5-us-geo": ModelPricing(
        name="Claude Sonnet 5.5 (US Residency 1.1x)",
        input_per_1m=2.00,
        cached_input_per_1m=0.20,
        output_per_1m=10.00,
        reasoning_per_1m=10.00,
        geo_multiplier=1.1,
    ),
    "gemini-4-argon": ModelPricing(
        name="Gemini 4 Argon",
        input_per_1m=4.00,
        cached_input_per_1m=0.40,
        output_per_1m=20.00,
        reasoning_per_1m=20.00,
    ),
    "gemini-3.8-flash-promo": ModelPricing(
        name="Gemini 3.8 Flash (Dec 2026 Promo)",
        input_per_1m=0.75,
        cached_input_per_1m=0.075,
        output_per_1m=3.75,
    ),
    "gemini-3.8-flash-std": ModelPricing(
        name="Gemini 3.8 Flash (Jan 2027 Standard 2x)",
        input_per_1m=1.50,
        cached_input_per_1m=0.15,
        output_per_1m=7.50,
    ),
}


@dataclass
class UsageEvent:
    user_id: str
    model_key: str
    input_tokens: int = 0
    cached_input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    web_search_calls: int = 0
    container_minutes: float = 0.0


def compute_event_cost_usd(
    event: UsageEvent,
    catalog: Dict[str, ModelPricing] = PRICING_CATALOG,
) -> float:
    """Calculate exact USD cost of a single LLM + agent tool event."""
    if event.model_key not in catalog:
        raise ValueError(f"Unknown model_key: {event.model_key}")
    p = catalog[event.model_key]

    token_cost = (
        (event.input_tokens / 1_000_000.0) * p.input_per_1m
        + (event.cached_input_tokens / 1_000_000.0) * p.cached_input_per_1m
        + (event.output_tokens / 1_000_000.0) * p.output_per_1m
        + (event.reasoning_tokens / 1_000_000.0) * p.reasoning_per_1m
    ) * p.geo_multiplier

    tool_cost = (
        (event.web_search_calls / 1000.0) * p.web_search_per_1k_calls
        + (event.container_minutes / 20.0) * p.container_per_20min
    )
    return round(token_cost + tool_cost, 6)


class CircuitBreakerTripped(Exception):
    """Raised when a user hits their hard credit or fair-use cap."""


@dataclass
class UserAccount:
    user_id: str
    plan_price_usd: float
    credits_balance: float  # 1 credit = $0.001 COGS (1,000 credits = $1.00 API cost)
    soft_warn_ratio: float = 0.80
    hard_cap_usd: Optional[float] = None
    spent_usd: float = 0.0
    warnings_triggered: int = 0
    events_count: int = 0
    degraded_mode: bool = False


class CreditGuard:
    """
    Per-user credit wallet + fair-use circuit breaker.
    Convert raw API COGS into user-facing credits with target gross margin.
    """

    def __init__(
        self,
        credits_per_usd_cogs: float = 1000.0,
        catalog: Dict[str, ModelPricing] = PRICING_CATALOG,
    ):
        self.credits_per_usd_cogs = credits_per_usd_cogs
        self.catalog = catalog
        self.accounts: Dict[str, UserAccount] = {}
        self.audit_log: List[Dict[str, object]] = []

    def register_user(
        self,
        user_id: str,
        plan_price_usd: float,
        target_margin: float = 0.70,
        hard_cap_usd: Optional[float] = None,
    ) -> UserAccount:
        """
        Allocate credits so that if a user consumes 100% of their allowance,
        your gross margin never drops below `target_margin`.
        """
        if not (0.0 <= target_margin < 1.0):
            raise ValueError("target_margin must be in [0.0, 1.0)")
        max_cogs_usd = round(plan_price_usd * (1.0 - target_margin), 4)
        credits = round(max_cogs_usd * self.credits_per_usd_cogs, 2)
        acct = UserAccount(
            user_id=user_id,
            plan_price_usd=plan_price_usd,
            credits_balance=credits,
            hard_cap_usd=hard_cap_usd if hard_cap_usd is not None else max_cogs_usd,
        )
        self.accounts[user_id] = acct
        return acct

    def meter_event(self, event: UsageEvent) -> Dict[str, object]:
        acct = self.accounts.get(event.user_id)
        if acct is None:
            raise KeyError(f"User {event.user_id} not registered")

        cost_usd = compute_event_cost_usd(event, self.catalog)
        credits_needed = round(cost_usd * self.credits_per_usd_cogs, 4)

        if acct.hard_cap_usd is not None and (acct.spent_usd + cost_usd) > acct.hard_cap_usd:
            acct.degraded_mode = True
            raise CircuitBreakerTripped(
                f"User {acct.user_id} exceeded hard COGS cap ${acct.hard_cap_usd:.2f} "
                f"(spent=${acct.spent_usd:.4f}, next=${cost_usd:.4f}). "
                "Route to economy model or prompt for credit top-up."
            )

        acct.spent_usd = round(acct.spent_usd + cost_usd, 6)
        acct.credits_balance = round(max(0.0, acct.credits_balance - credits_needed), 4)
        acct.events_count += 1

        utilization = (
            acct.spent_usd / acct.hard_cap_usd if acct.hard_cap_usd and acct.hard_cap_usd > 0 else 0.0
        )
        warned = False
        if utilization >= acct.soft_warn_ratio:
            acct.warnings_triggered += 1
            warned = True

        entry = {
            "user_id": acct.user_id,
            "model_key": event.model_key,
            "cost_usd": cost_usd,
            "credits_deducted": credits_needed,
            "credits_remaining": acct.credits_balance,
            "utilization_pct": round(utilization * 100, 1),
            "soft_warning": warned,
        }
        self.audit_log.append(entry)
        return entry


@dataclass
class CohortSegment:
    label: str
    users: int
    monthly_price_usd: float
    avg_requests_per_month: int
    model_key: str
    avg_input_tokens: int
    avg_cached_tokens: int
    avg_output_tokens: int
    avg_reasoning_tokens: int = 0
    avg_web_searches_per_req: float = 0.0
    avg_container_mins_per_req: float = 0.0


def simulate_cohort_margins(
    segments: List[CohortSegment],
    fixed_infra_usd: float = 50.0,
    catalog: Dict[str, ModelPricing] = PRICING_CATALOG,
) -> Dict[str, object]:
    """Simulate SaaS monthly P&L across free, normal, and 1% power-user cohorts."""
    total_revenue = 0.0
    total_cogs = 0.0
    breakdown = []

    for seg in segments:
        sample_event = UsageEvent(
            user_id="sim",
            model_key=seg.model_key,
            input_tokens=seg.avg_input_tokens,
            cached_input_tokens=seg.avg_cached_tokens,
            output_tokens=seg.avg_output_tokens,
            reasoning_tokens=seg.avg_reasoning_tokens,
            web_search_calls=1 if seg.avg_web_searches_per_req > 0 else 0,
            container_minutes=seg.avg_container_mins_per_req,
        )
        # Adjust fractional web search calls accurately
        base_cost = compute_event_cost_usd(
            UsageEvent(
                user_id="sim",
                model_key=seg.model_key,
                input_tokens=seg.avg_input_tokens,
                cached_input_tokens=seg.avg_cached_tokens,
                output_tokens=seg.avg_output_tokens,
                reasoning_tokens=seg.avg_reasoning_tokens,
                web_search_calls=0,
                container_minutes=seg.avg_container_mins_per_req,
            ),
            catalog,
        )
        search_cost = (
            seg.avg_web_searches_per_req / 1000.0
        ) * catalog[seg.model_key].web_search_per_1k_calls
        cost_per_req = base_cost + search_cost

        user_cogs = cost_per_req * seg.avg_requests_per_month
        seg_cogs = user_cogs * seg.users
        seg_rev = seg.monthly_price_usd * seg.users
        seg_profit = seg_rev - seg_cogs
        seg_margin = (seg_profit / seg_rev * 100.0) if seg_rev > 0 else -100.0

        total_revenue += seg_rev
        total_cogs += seg_cogs
        breakdown.append(
            {
                "segment": seg.label,
                "users": seg.users,
                "revenue_usd": round(seg_rev, 2),
                "cogs_usd": round(seg_cogs, 2),
                "cogs_per_user_usd": round(user_cogs, 2),
                "net_usd": round(seg_profit, 2),
                "gross_margin_pct": round(seg_margin, 1),
            }
        )

    net_profit = total_revenue - total_cogs - fixed_infra_usd
    overall_margin = ((total_revenue - total_cogs) / total_revenue * 100.0) if total_revenue > 0 else -100.0
    return {
        "total_revenue_usd": round(total_revenue, 2),
        "total_api_cogs_usd": round(total_cogs, 2),
        "fixed_infra_usd": round(fixed_infra_usd, 2),
        "net_profit_usd": round(net_profit, 2),
        "gross_margin_pct": round(overall_margin, 1),
        "segments": breakdown,
    }


def run_default_simulation(model_override: Optional[str] = None) -> Dict[str, object]:
    m_main = model_override or "gpt-6.2-sol"
    m_heavy = model_override or "gpt-6.2-astra"
    segments = [
        CohortSegment(
            label="Free Tier Drainers (800 users)",
            users=800,
            monthly_price_usd=0.0,
            avg_requests_per_month=45,
            model_key="gemini-3.8-flash-promo" if not model_override else model_override,
            avg_input_tokens=2500,
            avg_cached_tokens=500,
            avg_output_tokens=600,
        ),
        CohortSegment(
            label="Standard $19/mo Users (190 users)",
            users=190,
            monthly_price_usd=19.0,
            avg_requests_per_month=180,
            model_key=m_main,
            avg_input_tokens=4000,
            avg_cached_tokens=2000,
            avg_output_tokens=800,
            avg_reasoning_tokens=400,
            avg_web_searches_per_req=0.2,
        ),
        CohortSegment(
            label="Top 5% Power Users on $19 Flat-Rate (10 users)",
            users=10,
            monthly_price_usd=19.0,
            avg_requests_per_month=1400,
            model_key=m_heavy,
            avg_input_tokens=8000,
            avg_cached_tokens=2000,
            avg_output_tokens=1500,
            avg_reasoning_tokens=3000,
            avg_web_searches_per_req=0.5,
            avg_container_mins_per_req=2.0,
        ),
    ]
    return simulate_cohort_margins(segments)


def main() -> None:
    parser = argparse.ArgumentParser(description="AI SaaS Margin & Credit Metering Simulator")
    parser.add_argument("--simulate", action="store_true", help="Run flat-rate vs power-user margin simulation")
    parser.add_argument("--cliff-test", action="store_true", help="Compare Dec 2026 promo vs Jan 2027 2x Flash pricing")
    args = parser.parse_args()

    if args.cliff_test:
        dec = run_default_simulation(model_override="gemini-3.8-flash-promo")
        jan = run_default_simulation(model_override="gemini-3.8-flash-std")
        print("=== Jan 2027 Promo-Cliff Margin Stress Test ===")
        print(f"Dec 2026 Promo Gross Margin: {dec['gross_margin_pct']}% (Net: ${dec['net_profit_usd']})")
        print(f"Jan 2027 2x Std Gross Margin: {jan['gross_margin_pct']}% (Net: ${jan['net_profit_usd']})")
        return

    report = run_default_simulation()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
