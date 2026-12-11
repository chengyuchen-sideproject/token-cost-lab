# Agent Done-State Eval & Regression Gate Kit (v1.0)

Stop trusting AI coding agents when they say *"All fixed and tested!"*.

This zero-dependency Python 3.9+ kit gives solo developers and engineering teams a **deterministic Done-State verification gate** that runs locally or in GitHub Actions CI in milliseconds—with **$0 LLM judge cost**.

## What's Inside
- `eval_gate.py` — Zero-dependency Python CLI engine:
  - **Behavioral Contract Evals** (black-box CLI/JSON/exit-code verification)
  - **Adversarial Edge-Case Probes** (empty payloads, negative/overflow exploits, traceback detection)
  - **Diff Tamper & Blast-Radius Guard** (blocks deleted assertions, `@pytest.mark.skip`, `assert True`, `except: pass`, `@ts-ignore`, and oversized diffs)
  - Outputs clean **Text**, **Markdown PR tables**, or **JSON** with strict exit codes (`0` = PASS, `1` = BLOCK)
- `eval_suite.sample.json` — Ready-to-customize eval suite schema
- `test_eval_gate.py` — Full `unittest` suite proving every check works out of the box
- `practice-lab/` — Compare `broken_checkout.py` (classic AI "looks done" bugs) vs `fixed_checkout.py`
- `ci/github-actions-eval-gate.yml` — Drop-in GitHub Actions PR merge gate
- `mini-course/` — 4-lesson hands-on guide to deterministic agentic evals

## Quick Start (30 Seconds)
```bash
# 1. Verify the kit itself
python test_eval_gate.py

# 2. Run the sample behavioral + adversarial eval suite
python eval_gate.py run --suite eval_suite.sample.json --format markdown

# 3. Audit your current git diff for agent test tampering
git diff | python eval_gate.py diff-guard --max-files 6 --max-lines 250
```
