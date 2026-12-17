# AI Coding Agent Cost-Per-Task & 272K Context Cliff Guard Kit

Stop judging LLM bills by list price per million tokens. In late 2026, two silent traps dominate AI coding agent invoices:

1. **The 272K Context Threshold Cliff**: Crossing a long-context threshold on flagship models silently triggers higher per-token pricing across the entire prompt.
2. **The 3x–6x Output Verbosity Tax**: Coding agents love dumping full-file rewrites and verbose narration when a 15-line unified diff would do.

## What's Inside

- `mini-course/01-cost-per-task-and-272k-cliff-playbook.md` — 4-module hands-on mini-course on Cost-Per-Task FinOps
- `tools/cliff_guard.py` — Zero-dependency Python CLI to audit JSONL agent traces, flag 272K cliffs, compute Cost-Per-Task, and fail CI on budget breaches
- `prompts/verbosity-budget-templates.md` — Drop-in system prompt blocks that cut output tokens by 40–65%
- `ci/cost-per-task-gate.yml` — Ready-to-use GitHub Actions budget gate
- `practice-lab/sample_agent_traces.jsonl` — Realistic sample traces to test in 10 seconds

## 10-Second Quickstart

```bash
python tools/cliff_guard.py practice-lab/sample_agent_traces.jsonl
```

Run as a strict CI gate (exits 1 if any task exceeds `$2.00` or crosses the 272K context cliff):

```bash
python tools/cliff_guard.py practice-lab/sample_agent_traces.jsonl --max-cost-per-task 2.00 --fail-on-cliff
```
