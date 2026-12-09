# The Agentic Coding Context Diet Playbook (2026 Edition)
> How to stop "$20/mo AI coding plans" from turning into $150–$250/mo overage bills — without downgrading your code quality.

---

## 1. The $20/mo Illusion: Why Agentic Loops Eat Budgets Alive

In 2026, almost every major AI coding tool (Claude Code, Cursor / Grok Build, Copilot, Windsurf) advertises a $20/mo entry tier. Yet solo developers and teams routinely hit **$150–$250+/mo** in metered overages or stacked subscriptions.

Why? Because **agentic coding is not single-turn chat**. It is a quadratic context accumulator:

- **Turn 1**: System prompt (3k tokens) + user request (500) + repo grep (6k) = **9.5k input tokens**.
- **Turn 5**: Accumulated tool results + file reads + diffs = **38k input tokens**.
- **Turn 20**: A single messy test-fix loop easily hits **110k+ input tokens per turn**.
- Over 25 turns of fixing one stubborn bug, you don't pay for 110k tokens — you pay for the **sum of every turn** (~1.4M input tokens), PLUS **reasoning/thinking tokens billed at expensive output rates** ($15–$40 per 1M output tokens on frontier models like GPT-6.2 Astra or Claude Opus 5.5).

One unoptimized debugging session can quietly burn **$4 to $12** in raw API equivalent. Do that twice a day and your monthly budget is toast.

---

## 2. The 5 Rules of Context Discipline ("AgentDiet")

### Rule 1: Kill Silent Context Landmines Before Turn 1
Coding agents love running `grep`, `find`, or reading entire directories. If your repo does not explicitly ignore lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `Cargo.lock`), `dist/`, `build/`, `.next/`, `coverage/`, or large JSON/CSV fixtures, a single accidental read can inject **40,000+ junk tokens** that ride along for the next 30 turns.
- **Fix**: Run `03-scripts/token_bleed_auditor.py --write-ignores` in every repo.

### Rule 2: Compress Tool & Test Output by 80%
When an agent runs `pytest` or `jest` and 142 tests pass while 2 fail, dumping all 142 passing lines + verbose ANSI banners + full node_modules stack frames wastes thousands of tokens on every retry.
- **Fix**: Wrap test commands with `03-scripts/test_output_compressor.py -- <cmd>`. It strips passing noise and keeps only the failing test names, assertion diffs, and top 8 relevant stack frames.

### Rule 3: Hard-Reset Sessions Between Sub-Tasks ("Trajectory Reduction")
Recent agentic software engineering research (AgentDiet / Trajectory Reduction) proves that carrying stale exploration history into the implementation phase increases input tokens by **40%–60%** with **zero improvement** in task success rate.
- **Workflow**:
  1. **Explore & Plan** in Session A → write a 15-line `PLAN.md` (or copy the plan).
  2. **Clear / Start Fresh Session B** with only the plan + target files.
  3. **Commit & Clear** before starting the next feature.

### Rule 4: Protect Your Prompt Cache Prefix
Prompt caching gives you **75%–90% off** repeated input tokens — *only if your prefix stays byte-identical*.
- Put stable project architecture, conventions, and forbidden commands in `CLAUDE.md` / `.cursorrules` / `.clinerules`.
- Never inject dynamic timestamps, random IDs, or volatile git logs at the top of your system instructions.
- Keep your rules file concise (< 1,200 tokens) and stable across sessions.

### Rule 5: Smart-First Routing (Stop Using Frontier Models for Boilerplate)
Treat frontier reasoning models (Opus 5.5, GPT-6.2 Astra, Gemini 4 Argon) as **escalation engines**, not default typists:

| Task Type | Recommended Tier | Typical Cost Saving |
|---|---|---|
| Repo search, boilerplate, CSS tweaks, JSDoc, unit test scaffolding | Flash / Mini / Scout / DeepSeek Flash | **80%–95%** |
| Standard multi-file feature work & refactoring | Sonnet 5.5 / GPT-6.2 Sol / Gemini 3.8 Flash | **50%–70%** |
| Complex concurrency bugs, architecture design, security audits | Opus 5.5 / GPT-6.2 Astra / Gemini 4 Argon | Use strictly on escalation |

---

## 3. Thinking-Token Guardrails

Reasoning models bill internal chain-of-thought as **output tokens**. A model spending 4,000 thinking tokens to rename a CSS variable costs 10x more than the actual 50-token diff.
- Set default reasoning effort to **low/medium** for routine edits.
- Reserve **high reasoning effort** strictly for root-cause debugging and multi-service architecture.
- Instruct the agent in your rules file: *"Do not over-analyze trivial edits; apply minimal targeted diffs."*

---

## 4. Weekly 3-Minute FinOps Habit

Every Friday:
1. Log your actual spend in `04-agent-budget-tracker.csv`.
2. Check if any single tool crossed 60% of its monthly cap before Day 15.
3. Audit your largest repo with `token_bleed_auditor.py` after adding new dependencies or datasets.
4. Compare live model pricing at [tokens.sysadminplaybook.com](https://tokens.sysadminplaybook.com/) before renewing any $100–$200/mo flat tier.
