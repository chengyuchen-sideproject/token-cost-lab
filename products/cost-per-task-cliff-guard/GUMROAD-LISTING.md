# Gumroad Listing Copy — AI Coding Agent Cost-Per-Task & 272K Context Cliff Guard Kit

- **Product Name**: AI Coding Agent Cost-Per-Task & 272K Context Cliff Guard Kit
- **Slug**: `cost-per-task-cliff-guard`
- **Price**: `$19` (One-time download; compatible with `LAUNCH50` 50% off -> `$9.50`)
- **Summary**: Stop guessing LLM spend from list prices. Audit true Cost-Per-Task, block 272K long-context billing cliffs in CI, and cut 3x–6x output verbosity waste by 40–65%.

## Description

In late 2026, "price per million tokens" is a vanity metric. Autonomous coding agents blow past budgets for two quiet reasons:

1. **The 272K Context Threshold Cliff** — Crossing long-context limits doubles the rate on the *entire* prompt.
2. **The 3x–6x Output Verbosity Tax** — Agents rewriting full 400-line files instead of emitting a 15-line diff.

This kit gives you a zero-dependency Python CLI, a GitHub Actions CI budget gate, drop-in output-slimming prompts, and a 4-module hands-on mini-course so you can measure and cap **real Cost-Per-Task** in 10 minutes.

### What You Get (Instant ZIP Download)
- **Zero-Dependency Python CLI (`cliff_guard.py`)**: Parses JSONL agent traces, calculates exact Cost-Per-Task (with cache discounts & cliff multipliers), flags output-heavy tasks, and exits non-zero in CI on budget/cliff breaches.
- **4-Module Hands-On Mini-Course**: Practical FinOps playbook covering Cost-Per-Task math, 272K cliff compaction, output verbosity budgets, and CI enforcement.
- **Drop-In Verbosity Budget Prompts**: Static system-prompt templates (Diff-Only Patch Mode, Pre-240K Compaction, Terse JSON CI Mode) that preserve Prompt Cache hits.
- **GitHub Actions CI Gate (`cost-per-task-gate.yml`)**: Plug-and-play workflow to stop runaway agent PRs before merge.
- **Practice Lab (`sample_agent_traces.jsonl`)**: Run and see cliff + verbosity alerts in 10 seconds.

### Who This Is For
- Solo builders & indie devs running autonomous coding agents on BYOK APIs
- Engineering teams tired of surprise monthly LLM invoices
- Anyone migrating from naive "cost per token" spreadsheets to real Cost-Per-Task guardrails
