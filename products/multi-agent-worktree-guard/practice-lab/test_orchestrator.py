#!/usr/bin/env python3
"""Unit tests for worktree_orchestrator.py and agent_budget_gate.py."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import agent_budget_gate as gate  # noqa: E402
import worktree_orchestrator as orch  # noqa: E402


class TestMultiAgentWorktreeGuard(unittest.TestCase):
    def setUp(self):
        self.cfg_path = ROOT / "practice-lab" / "ownership.json"
        self.cfg = orch.load_config(self.cfg_path)

    def test_valid_config_passes(self):
        self.assertEqual(orch.validate_config(self.cfg), [])

    def test_overlapping_config_fails(self):
        bad = {
            "agents": {
                "a1": {"branch": "agent/a1", "owned_paths": ["src/auth/**"]},
                "a2": {"branch": "agent/a2", "owned_paths": ["src/auth/login.ts"]},
            }
        }
        errs = orch.validate_config(bad)
        self.assertTrue(any("overlap" in e.lower() for e in errs))

    def test_audit_diff_catches_out_of_scope_files(self):
        ok_files = ["src/components/Table.tsx", "src/styles/table.css"]
        self.assertEqual(orch.audit_changed_files(self.cfg, "agent-ui", ok_files), [])

        bad_files = ["src/components/Table.tsx", "src/auth/session.ts"]
        violations = orch.audit_changed_files(self.cfg, "agent-ui", bad_files)
        self.assertEqual(violations, ["src/auth/session.ts"])

    def test_budget_gate_ok_and_trip(self):
        log_path = ROOT / "practice-lab" / "sample_multi_agent_usage.jsonl"
        _, total, breaches = gate.evaluate_budget(log_path, 3.0, 12, 10.0)
        self.assertAlmostEqual(total, 0.52, places=2)
        self.assertEqual(breaches, [])

        with tempfile.TemporaryDirectory() as td:
            runaway = Path(td) / "runaway.jsonl"
            lines = [
                json.dumps({"agent": "agent-ui", "turn": i, "input_tokens": 90000, "output_tokens": 2000, "cost_usd": 0.45})
                for i in range(1, 10)
            ]
            runaway.write_text("\n".join(lines), encoding="utf-8")
            _, _, trip_breaches = gate.evaluate_budget(runaway, 3.0, 12, 10.0)
            self.assertTrue(any("AGENT_USD_CAP" in b for b in trip_breaches))


if __name__ == "__main__":
    unittest.main()
