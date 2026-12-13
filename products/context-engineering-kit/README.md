# Context Engineering & Anti-Rot Playbook + CLI Auditor

Stop losing 30% of your coding day to **context rot**, **lost-in-the-middle hallucinations**, and **bloated `.cursorrules` / `CLAUDE.md` files** that silently bust your 90% prompt cache.

Zero-dependency Python 3.9+ toolkit + 3-lesson hands-on mini-course for solo developers and engineering teams using Claude Code, Cursor, Windsurf, or GitHub Copilot.

## What's Inside
- `context_audit.py` — Zero-dependency CLI (`audit` + `snapshot`):
  - Scans `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `SPEC.md`, `.cursorrules`, `.cursor/rules/*`, and `.github/copilot-instructions.md`
  - Flags oversized files, cache-busting dynamic timestamps, heavy inline code dumps, duplicate bullets, and conflicting `always use` / `never use` directives
  - Generates compact `< 300 token` `SESSION_STATE.md` handoff snapshots so you can reset poisoned threads without losing progress
- `test_context_audit.py` — Full `unittest` suite
- `templates/` — Ready-to-use `CLAUDE.md.template` and `AGENTS.md.template` built for Progressive Disclosure
- `ci/context-budget-gate.yml` — Drop-in GitHub Actions PR gate to enforce context token budgets
- `mini-course/` — 3 concise, practical lessons on beating the 1M-context trap, progressive disclosure, and deterministic state snapshotting

## Quick Start
```bash
# 1. Audit your repo's always-loaded context files
python context_audit.py audit --root . --max-total-tokens 4500

# 2. Snapshot state before resetting a bloated agent thread
python context_audit.py snapshot \
  --goal "Finish Stripe webhook idempotency" \
  --next-step "Add replay test in tests/test_webhook.py"

# 3. Verify the toolkit's own unit tests
python -m unittest discover -s . -p "test_*.py"
```
