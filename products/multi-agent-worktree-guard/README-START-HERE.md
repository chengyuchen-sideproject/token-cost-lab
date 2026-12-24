# Multi-Agent Git Worktree & Concurrency Guard Kit (v1.0)

Stop 3–5 parallel AI coding agents (Claude Code, OpenCode, Cursor, Codex, Aider) from overwriting each other's files, causing 600-line merge conflicts, and burning $40+/hour in runaway retry loops.

**Zero external dependencies.** Everything runs on Python 3.9+ standard library and standard `git`.

---

## What Is Inside

| Path | What It Does |
| :--- | :--- |
| `mini-course/01-why-parallel-agents-collide.md` | Lesson 1: Anatomy of parallel agent overwrites & retry-loop token spirals |
| `mini-course/02-git-worktree-and-ownership-locks.md` | Lesson 2: 1-Agent-1-Worktree architecture + `ownership.json` boundary locks |
| `mini-course/03-merge-gates-and-budget-breakers.md` | Lesson 3: Automated PR merge gates + per-agent dollar/turn circuit breakers |
| `tools/worktree_orchestrator.py` | CLI to spawn isolated worktrees, validate path ownership, detect cross-agent overlaps, and clean up safely |
| `tools/agent_budget_gate.py` | CLI circuit breaker that audits multi-agent JSONL spend/turn logs and fails fast on runaway workers |
| `ci/multi-agent-merge-gate.yml` | Drop-in GitHub Actions workflow to block out-of-scope agent PRs before review |
| `practice-lab/` | Sample `ownership.json`, simulated multi-agent spend log, and unit test suite (`test_orchestrator.py`) |

---

## 2-Minute Quick Start

1. **Verify everything works locally:**
   ```bash
   python practice-lab/test_orchestrator.py
   ```
2. **Validate your ownership config for overlapping globs:**
   ```bash
   python tools/worktree_orchestrator.py check-config --config practice-lab/ownership.json
   ```
3. **Spawn isolated worktrees for your parallel agents (in any git repo):**
   ```bash
   python tools/worktree_orchestrator.py spawn --config practice-lab/ownership.json --base main
   ```
4. **Audit multi-agent spend & turn budgets:**
   ```bash
   python tools/agent_budget_gate.py --log practice-lab/sample_multi_agent_usage.jsonl --max-usd-per-agent 3.0 --max-turns 12 --max-total-usd 10.0
   ```
5. **Copy `ci/multi-agent-merge-gate.yml`** into your repo's `.github/workflows/` to automatically enforce agent file boundaries on every PR.

---

## License & Support

Commercial and personal use included for your projects and team repos.
Questions or updates: https://tokens.sysadminplaybook.com/
