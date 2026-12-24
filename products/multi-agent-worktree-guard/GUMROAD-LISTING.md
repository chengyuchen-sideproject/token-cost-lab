# Gumroad Listing Copy — Multi-Agent Git Worktree & Concurrency Guard Kit

- **Product Name:** Multi-Agent Git Worktree & Concurrency Guard Kit (Mini-Course + CLI + CI Gate)
- **URL Slug:** `multi-agent-worktree-guard`
- **Price:** `$15 USD` (Launch 50% off code: `LAUNCH50` → `$7.50 USD`)
- **Summary (Short):** Stop parallel AI coding agents (Claude Code, OpenCode, Cursor, Codex) from overwriting files, triggering giant merge conflicts, and burning $40/hr in retry loops. Includes 3-lesson mini-course, zero-dep Python CLI orchestrator, per-agent budget circuit breaker, and GitHub Actions merge gate.

---

## Full Description (Paste into Gumroad)

Running 3 to 5 AI coding agents in parallel feels like a superpower—until:

- Agent A and Agent B edit `src/auth.ts` at the same time and silently wipe out each other's changes.
- Agent A sees its tests mysteriously fail and enters a 20-turn retry spiral.
- You come back from getting coffee to a 900-line merge conflict and a **$42 API bill**.

**Multi-Agent Git Worktree & Concurrency Guard Kit** gives you the boring, deterministic guardrails that make parallel agentic coding safe, auditable, and cheap.

### What You Get Inside the ZIP

1. **3-Lesson Hands-On Mini-Course (Markdown Playbook)**
   - *Lesson 1:* Why shared working directories break multi-agent loops (and the math of retry spirals).
   - *Lesson 2:* The 1-Agent-1-Worktree pattern + declarative `ownership.json` path locks.
   - *Lesson 3:* Automated merge gates & per-agent dollar/turn circuit breakers.
2. **`worktree_orchestrator.py` (Zero-Dependency Python CLI)**
   - Spawns isolated `git worktree` directories and branches per agent in one command.
   - Detects overlapping path globs in `ownership.json` *before* agents start.
   - Verifies every agent's `git diff` against its allowed paths and flags unasked "helpful" refactors immediately.
   - Safely tears down and prunes finished worktrees.
3. **`agent_budget_gate.py` (Multi-Agent Spend & Turn Circuit Breaker)**
   - Parses JSONL usage logs across concurrent workers.
   - Enforces hard per-agent dollar caps, total session dollar caps, and max turn limits (returns non-zero exit code for CI/wrapper scripts).
4. **Drop-In GitHub Actions Workflow (`multi-agent-merge-gate.yml`)**
   - Automatically blocks PRs when an agent touches files outside its declared ownership scope.
5. **Working Practice Lab & Automated Tests**
   - Sample `ownership.json`, realistic multi-agent spend log, and passing unit tests (`test_orchestrator.py`).

### Requirements
- Python 3.9+ (standard library only — zero `pip install` required)
- Git 2.20+

**One-time payment. Zero subscriptions. Commercial use included.**
