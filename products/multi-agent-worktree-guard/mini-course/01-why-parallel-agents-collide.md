# Lesson 1: Why Parallel AI Coding Agents Collide (and Burn Your Quota Like Oil on Fire)

## The 2026 Multi-Agent Reality

Running a single coding agent in your terminal is predictable. Running 3 to 5 agents concurrently on the same repository introduces three failure modes that compound each other:

### 1. Shared Working Directory Race Conditions
When two agents operate in the same checkout:
- Agent 1 edits `src/api/orders.ts` and runs `pytest` / `vitest`.
- While tests are running, Agent 2 formats or refactors `src/api/orders.ts`.
- Agent 1's test runner now fails on code *it didn't write*.
- Worse, `git add -A` inside Agent 2 sweeps Agent 1's half-finished edits into the wrong branch.

### 2. The Retry-Loop Cost Multiplier
A single stuck agent in a 20-turn retry loop re-sends the growing conversation history + error traces every turn.
- Turn 1: 15k input tokens
- Turn 10: 90k input tokens
- Turn 20: 180k input tokens
- Total for 1 stuck agent: ~2M input tokens ($6–$12 on frontier models).

When **4 parallel agents** trigger each other's test failures, you hit **4x simultaneous retry loops**—burning **$30–$50 in under 30 minutes** before you notice.

### 3. "Unasked Helpful Refactors" Across Module Boundaries
Frontier models love to be helpful. Ask an agent to fix a table alignment bug in `src/components/PricingTable.tsx`, and it may "clean up" `src/utils/formatCurrency.ts` and `src/auth/session.ts` while it's there.
When another agent owns `src/auth/**`, you get an unmergeable diff storm.

## The Solution Architecture (Preview)
Never rely on prompt politeness ("please don't touch other files"). Enforce three deterministic layers outside the LLM:
1. **Filesystem Isolation:** 1 Agent = 1 `git worktree`.
2. **Ownership Locks:** Declarative `ownership.json` verified against `git diff --name-only`.
3. **Hard Budget Circuit Breakers:** Per-agent dollar cap + turn cap enforced in code.

Proceed to `02-git-worktree-and-ownership-locks.md`.
