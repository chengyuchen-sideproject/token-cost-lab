#!/usr/bin/env python3
"""Unit tests for LLM Multi-Model Router & Reasoning Tax Auditor."""

from pathlib import Path
import unittest

from router import route_task
from reasoning_audit import audit_jsonl


class TestRouterAndAudit(unittest.TestCase):
    def test_routine_task_routes_to_tier1(self) -> None:
        d = route_task("Fix a typo and add a semicolon on line 42", files_touched=1)
        self.assertEqual(d.tier, "tier1_flash")
        self.assertEqual(d.max_reasoning_tokens, 0)
        self.assertTrue(d.budget_ok)

    def test_multi_file_feature_routes_to_tier2(self) -> None:
        d = route_task("Implement billing export endpoint with unit tests", files_touched=3, retry_count=1)
        self.assertEqual(d.tier, "tier2_workhorse")
        self.assertTrue(d.budget_ok)

    def test_hard_architecture_routes_to_tier3_with_budget(self) -> None:
        d = route_task(
            "Debug distributed race condition and deadlock in payment queue",
            files_touched=6,
            retry_count=2,
            budget_usd=1.00,
        )
        self.assertEqual(d.tier, "tier3_frontier")
        self.assertLessEqual(d.max_reasoning_tokens, 4096)
        self.assertTrue(d.budget_ok)

    def test_tight_budget_downgrades_tier3(self) -> None:
        d = route_task(
            "Debug distributed race condition and deadlock in payment queue",
            files_touched=6,
            retry_count=2,
            budget_usd=0.05,
        )
        self.assertNotEqual(d.tier, "tier3_frontier")
        self.assertTrue(any("budget_downgrade" in r for r in d.reasons))

    def test_reasoning_audit_detects_high_tax_and_savings(self) -> None:
        sample = Path(__file__).resolve().parent / "sample_usage.jsonl"
        report = audit_jsonl(sample)
        self.assertEqual(report["calls_audited"], 5)
        self.assertGreaterEqual(report["high_tax_alerts_4x_plus"], 3)
        self.assertGreater(report["projected_savings_pct"], 50.0)


if __name__ == "__main__":
    unittest.main()
