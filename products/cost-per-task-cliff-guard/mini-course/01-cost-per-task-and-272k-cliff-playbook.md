# Mini-Course: Cost-Per-Task & 272K Context Cliff Engineering (2026/2027 Edition)

## Module 1: Why Cost-Per-Token Is a Vanity Metric

Comparing `$2/1M` vs `$8/1M` on a pricing page tells you almost nothing about what an autonomous coding agent actually costs to ship a PR.

Real unit economics is **Cost-Per-Merged-Task**:

```
Cost-Per-Task = Sum(uncached_input + cached_input + output_tokens * output_multiplier) / completed_tasks
```

A cheap model that loops 9 times to fix a TypeScript error often costs **more** than a mid-tier workhorse that lands it in 2 turns with 85% prompt cache hits.

### Lab Check
Run the included auditor against `practice-lab/sample_agent_traces.jsonl`:
```bash
python tools/cliff_guard.py practice-lab/sample_agent_traces.jsonl
```
Notice how `task-auth-refactor` crosses 272,000 input tokens on turn 4 and immediately triggers the 2x long-context tier penalty.

---

## Module 2: Avoiding the 272K Context Threshold Cliff

Several flagship models apply a step-function surcharge once a single request crosses ~272K input tokens (or 200K on older tiers). Unlike marginal tax brackets, **the higher rate applies to the entire prompt**, not just the tokens above 272K.

### 3 Production Guardrails
1. **Hard Pre-Flight Ceiling at 240K Tokens**: Compact tool outputs and drop stale terminal logs before hitting 250K.
2. **Summarize Build/Test Logs Before Re-Injection**: Never paste 8,000 lines of `pytest` or `tsc` output into the next turn; extract only the first 30 failing lines.
3. **CI Cliff Assertion**: Fail nightly agent evals whenever any trace crosses `272_000` input tokens (`--fail-on-cliff`).

---

## Module 3: Cutting the 3x–6x Output Verbosity Tax

Output tokens cost **3x to 6x** more than input tokens across every major provider. Coding agents waste 40–65% of output tokens on:
- Repeating entire 400-line files when only 12 lines changed
- Narrating every step ("Certainly! Let me analyze the file...")
- Echoing unchanged imports and comments

Copy the drop-in blocks from `prompts/verbosity-budget-templates.md` into your agent's system prompt to enforce **unified diff / search-replace edits** and hard verbosity caps.

---

## Module 4: Wiring the Automated CI Cost Gate

Drop `ci/cost-per-task-gate.yml` into `.github/workflows/` so every agent benchmark or nightly eval automatically checks:
- Average and max Cost-Per-Task (`--max-cost-per-task`)
- Zero 272K Context Cliff violations (`--fail-on-cliff`)
- Output-to-Input ratio alerts (`--max-output-ratio 0.35`)
