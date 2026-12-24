# Lesson 3: Automated Merge Gates & Per-Agent Budget Circuit Breakers

## Layer 1: Stop Out-of-Scope PRs in GitHub Actions

Even with isolated worktrees, an agent might modify a file outside its owned globs and push a PR.
Drop `ci/multi-agent-merge-gate.yml` into `.github/workflows/`. On every PR whose branch starts with `agent/`:
1. It extracts the agent ID from the branch name (e.g., `agent/ui-table` -> `agent-ui` or matches `branch` in `ownership.json`).
2. It runs `git diff --name-only origin/main...HEAD`.
3. It runs `worktree_orchestrator.py audit-diff`.
4. Any out-of-scope file immediately fails the PR check before a human reviewer wastes a single minute.

## Layer 2: Per-Agent Dollar & Turn Circuit Breaker

Use `tools/agent_budget_gate.py` to monitor JSONL telemetry from your wrapper script, LiteLLM proxy, or local agent runner:

```json
{"timestamp":"2026-12-24T10:01:00Z","agent":"agent-auth","turn":1,"input_tokens":14000,"output_tokens":1200,"cost_usd":0.06}
```

Run the gate:

```bash
python tools/agent_budget_gate.py \
  --log practice-lab/sample_multi_agent_usage.jsonl \
  --max-usd-per-agent 3.0 \
  --max-turns 12 \
  --max-total-usd 10.0
```

### Recommended Production Caps (Late 2026)
- **Routine feature / UI slice:** `max_turns = 10`, `max_usd = $2.00`
- **Backend refactor + test fix:** `max_turns = 14`, `max_usd = $4.50`
- **Total parallel swarm session:** `max_total_usd = $12.00`

When any worker trips the circuit breaker, `agent_budget_gate.py` prints a clear per-agent breakdown table and exits with code `2` so your orchestrator shell script can `kill` the runaway process immediately.

## Recommended Daily Workflow Checklist
1. Commit shared interfaces/types on `main`.
2. Update `ownership.json` and run `check-config`.
3. Run `spawn` to create clean worktrees.
4. Launch agents inside their respective worktree directories with budget logging enabled.
5. Run `audit-diff` + `agent_budget_gate.py` before merging.
6. Run `cleanup` to remove merged worktrees and keep your disk spotless.
