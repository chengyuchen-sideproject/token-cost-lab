import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import vibe_sec_audit
import dep_slopsquat_guard


class TestVibeSecurityGuards(unittest.TestCase):
    def test_vibe_sec_audit_catches_footguns(self):
        lab = Path(__file__).resolve().parent
        findings = vibe_sec_audit.scan_target(lab / "vulnerable_app.js")
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("VSEC-001", rule_ids)
        self.assertIn("VSEC-002", rule_ids)
        self.assertIn("VSEC-003", rule_ids)
        self.assertIn("VSEC-006", rule_ids)
        self.assertIn("VSEC-010", rule_ids)

    def test_dep_slopsquat_guard_catches_supply_chain_risks(self):
        lab = Path(__file__).resolve().parent
        findings = dep_slopsquat_guard.audit_directory(lab)
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("DEP-001", rule_ids)
        self.assertIn("DEP-002", rule_ids)
        self.assertIn("DEP-003", rule_ids)
        self.assertIn("DEP-004", rule_ids)
        self.assertIn("DEP-005", rule_ids)


if __name__ == "__main__":
    unittest.main()
