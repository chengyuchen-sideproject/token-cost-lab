import tempfile
import unittest
from pathlib import Path

from context_audit import estimate_tokens, generate_snapshot, run_audit


class TestContextAudit(unittest.TestCase):
    def test_clean_repo_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CLAUDE.md").write_text(
                "# Project Rules\n- Keep functions pure.\n- Run unit tests before PR.\n",
                encoding="utf-8",
            )
            report = run_audit(root, max_total_tokens=4500, max_file_tokens=2000, extra_paths=[])
            self.assertEqual(report["verdict"], "PASS")
            self.assertEqual(report["total_files"], 1)
            self.assertEqual(report["warning_count"], 0)

    def test_cache_buster_and_conflict_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "Current time: 2026-12-13T19:55\n"
                "- Never use lodash in utils.\n"
                "- Always use lodash for deep clone.\n",
                encoding="utf-8",
            )
            report = run_audit(root, max_total_tokens=4500, max_file_tokens=2000, extra_paths=[])
            self.assertEqual(report["verdict"], "WARN")
            warnings = report["files"][0]["warnings"]
            self.assertTrue(any("Cache-buster" in w for w in warnings))
            self.assertTrue(any("Conflicting" in w for w in warnings))

    def test_total_budget_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CLAUDE.md").write_text("word " * 4000, encoding="utf-8")
            report = run_audit(root, max_total_tokens=1000, max_file_tokens=800, extra_paths=[])
            self.assertEqual(report["verdict"], "BLOCK")
            self.assertGreater(report["total_est_tokens"], 1000)

    def test_snapshot_generation_is_compact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = generate_snapshot(
                root,
                goal="Refactor checkout rounding to Decimal.",
                next_step="Update price_calc.py and run test_checkout.py.",
                output_path=root / "SESSION_STATE.md",
            )
            self.assertTrue(out.exists())
            tokens = estimate_tokens(out.read_text(encoding="utf-8"))
            self.assertLess(tokens, 400)


if __name__ == "__main__":
    unittest.main()
