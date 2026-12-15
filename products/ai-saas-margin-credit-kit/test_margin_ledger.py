import unittest

from margin_ledger import (
    CircuitBreakerTripped,
    CreditGuard,
    UsageEvent,
    compute_event_cost_usd,
    run_default_simulation,
)


class TestMarginLedger(unittest.TestCase):
    def test_tool_and_reasoning_cost_included(self):
        event = UsageEvent(
            user_id="u1",
            model_key="gpt-6.2-astra",
            input_tokens=10_000,
            cached_input_tokens=0,
            output_tokens=2_000,
            reasoning_tokens=5_000,
            web_search_calls=4,
            container_minutes=20.0,
        )
        # Input: 0.08, Output: 0.08, Reasoning: 0.20, Web Search: 0.10, Container: 0.12 -> 0.58
        cost = compute_event_cost_usd(event)
        self.assertAlmostEqual(cost, 0.58, places=4)

    def test_geo_residency_multiplier(self):
        base = compute_event_cost_usd(
            UsageEvent("u1", "claude-sonnet-5.5", input_tokens=1_000_000, output_tokens=100_000)
        )
        geo = compute_event_cost_usd(
            UsageEvent("u1", "claude-sonnet-5.5-us-geo", input_tokens=1_000_000, output_tokens=100_000)
        )
        self.assertAlmostEqual(geo, round(base * 1.1, 6), places=4)

    def test_credit_guard_circuit_breaker(self):
        guard = CreditGuard()
        # $19 plan at 70% target margin -> max COGS = $5.70
        acct = guard.register_user("power_user", plan_price_usd=19.0, target_margin=0.70)
        self.assertAlmostEqual(acct.hard_cap_usd, 5.70, places=2)

        big_event = UsageEvent(
            user_id="power_user",
            model_key="gpt-6.2-astra",
            input_tokens=500_000,
            output_tokens=100_000,
            reasoning_tokens=100_000,
        )
        # Cost = $4 + $4 + $4 = $12.00 > $5.70 cap -> must trip
        with self.assertRaises(CircuitBreakerTripped):
            guard.meter_event(big_event)
        self.assertTrue(acct.degraded_mode)

    def test_default_simulation_detects_power_user_bleed(self):
        report = run_default_simulation()
        self.assertLess(report["gross_margin_pct"], 50.0)
        power_seg = report["segments"][2]
        self.assertLess(power_seg["net_usd"], 0.0)


if __name__ == "__main__":
    unittest.main()
