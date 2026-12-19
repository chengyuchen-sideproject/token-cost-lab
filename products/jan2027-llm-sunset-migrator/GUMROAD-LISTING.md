# Gumroad Listing Copy — Jan 2027 LLM Sunset & Price-Cliff Migration Kit

- **Product Name**: Jan 2027 LLM Sunset & Price-Cliff Migration Kit (CLI + 4-Module Mini-Course)
- **Slug**: `jan2027-llm-sunset-migrator`
- **Price**: `$19` (One-time download; compatible with `LAUNCH50` 50% off -> `$9.50`)
- **Cover Image**: `dist/cover-jan2027-llm-sunset-migrator.jpg`
- **ZIP Deliverable**: `dist/jan2027-llm-sunset-migrator-v1.0.zip`
- **Summary**: Don't wake up to a 2x Gemini bill on Jan 1 or dead `gpt-4o`/`gpt-4.1` production endpoints on Jan 14. Audit every repo & trace log in 5 seconds with zero-dependency Python CLIs, CI gates, and a 4-module migration playbook.

## Description

Between **January 1 and January 14, 2027**, three quiet API changes hit solo developers and engineering teams back-to-back:

1. **Jan 1, 2027 — Gemini Flash 2x Price Cliff**: Promotional rates for `gemini-3.8-flash` & `gemini-3.6-flash` expire and double overnight (`$0.75 -> $1.50` in, `$3.75 -> $7.50` out, cache storage `$0.50 -> $1.00/hr`).
2. **Jan 12, 2027 — Gemini 4 `1.25x` Cache-Write Fee**: Cache writes move to `1.25x` base input with a 5-minute minimum TTL — meaning low-reuse caches silently *increase* your bill.
3. **Jan 14, 2027 — Hard OpenAI Legacy Shutdown**: `gpt-4o`, `gpt-4o-mini`, `gpt-4.1`, `gpt-4.1-mini`, `tts-1`, and `tts-1-hd` are permanently retired. Any forgotten string in a cron job, GitHub Action, or customer bot breaks with hard 404/410 errors.

Plus, after the **December 2026 PostHog MCP breach** (where 329 plaintext AI provider keys were harvested from LLM traces), migrating without auditing your logs for leaked `sk-proj-` / `sk-ant-` / `AIza` keys leaves a second time bomb ticking.

This kit gives you **3 zero-dependency Python 3.9+ CLIs**, a **drop-in GitHub Actions PR gate**, a **4-module practical mini-course**, and a **ready-to-run practice lab** so you finish your entire 2027 migration cleanly in one afternoon.

### What You Get (Instant ZIP Download)
- **`sunset_repo_scanner.py` (Zero-Dep Python CLI)**: Scans code, YAML, JSON, `.env.example`, and `.jsonl` LLM traces in seconds. Flags retiring OpenAI models, 2x Gemini Flash cliffs, legacy `ft:*` fine-tunes, sub-5m cache TTLs, and plaintext AI provider API keys (masked safely in output). Supports `--json`, `--fail-on-critical`, and `--fail-on-secret`.
- **`cache_write_breakeven.py` (Zero-Dep Python CLI)**: Proves the exact break-even hit count for Jan 12 Gemini 4 `1.25x` cache writes + calculates 50% Batch / DeepSeek V4 off-peak routing savings.
- **`shadow_migrator.py` (Zero-Dep Replay Harness)**: Validates JSON-schema parity, latency, and cost delta between legacy and replacement models on golden fixtures before flipping production traffic.
- **`jan2027-sunset-gate.yml` (GitHub Actions CI Gate)**: Blocks any PR that re-introduces retired model IDs or plaintext AI provider keys.
- **4-Module Hands-On Mini-Course**:
  1. The Dec 15 – Jan 14 Blast Radius & Migration Calendar
  2. Zero-Downtime `gpt-4o` / `gpt-4.1` Cutover Matrix (Structured Outputs & Tool-Calling Gotchas)
  3. Surviving the Gemini 2x Flash Cliff & `1.25x` Cache-Write Break-Even Math
  4. The PostHog MCP Postmortem: Zero-Secret Trace Redaction Middleware
- **Practice Lab**: Realistic legacy bot, workflow YAML, synthetic trace log with masked test keys, and golden eval JSONL so you can test every tool in 10 seconds.

### Who This Is For
- Solo builders & indie SaaS founders running production bots, cron jobs, or micro-SaaS on OpenAI / Gemini APIs
- Engineering teams auditing multiple repos before the Jan 1 and Jan 14, 2027 deadlines
- Developers who want zero-dependency, auditable Python scripts instead of paying another monthly SaaS subscription

### Tags
`llm`, `openai`, `gemini`, `finops`, `python`, `devops`, `ai-engineering`, `migration`
