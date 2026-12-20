# Gumroad Listing Copy — AI Dev Subscription vs. BYOK Break-Even & Quota Audit Kit

- **Product Name**: AI Dev Subscription vs. BYOK Break-Even & Quota Audit Kit (3 CLIs + 4-Module Mini-Course)
- **Slug**: `ai-sub-vs-byok-audit-kit`
- **Price**: `$19` (One-time download; compatible with `LAUNCH50` 50% off -> `$9.50`)
- **Cover Image**: `dist/cover-ai-sub-vs-byok-audit-kit.jpg`
- **ZIP Deliverable**: `dist/ai-sub-vs-byok-audit-kit-v1.0.zip`
- **Summary**: Stop accidentally burning $150–$250/mo on stacked AI coding plans. Calculate your exact Subsidy Ratio, flat-rate vs. BYOK break-even turns/day, and enforce a local API spend circuit breaker with 3 zero-dependency Python CLIs + a 4-module hands-on mini-course.

## Description

In late 2026, solo developers and engineering teams are quietly drifting into **$150 to $250+/month per developer** in stacked AI tools: Cursor Pro/Ultra + Claude Code Max ($100/$200) + GitHub Copilot Pro+ ($39) + ChatGPT Plus + OpenRouter credits.

Here is the twist nobody calculates before canceling or upgrading:
- **Some flat-rate plans are massive bargains** — heavy autonomous agent users routinely extract **$400 to $1,000+ of equivalent raw API value** out of a $100 flat-rate plan (`Subsidy Ratio > 3.0x`).
- **Other stacked plans are pure dead weight** — overlapping IDE + terminal seats sitting at 15% utilization burn **$80 to $160/month** for zero extra output.
- **And for bursty workflows**, BYOK (Cline / Aider / OpenCode + OpenRouter) with **90% Prompt Caching + DeepSeek V4 / Qwen3 Coder two-tier routing** beats flat-rate subscriptions by **4x**.

This kit gives you **3 zero-dependency Python 3.9+ CLIs**, a **4-module hands-on mini-course**, a **ready-to-run practice lab**, and a **GitHub Actions monthly audit workflow** so you can audit your exact numbers in 5 minutes and stop paying for duplicate AI seats.

### What You Get (Instant ZIP Download)
- **`sub_stack_auditor.py` (Zero-Dep Python CLI)**: Reads your monthly subscriptions + coding-agent session logs, computes raw API equivalent value (with & without prompt caching), calculates each tool's **Subsidy Ratio**, detects overlapping IDE/CLI/chat seats, and outputs a prioritized **Keep / Downgrade / Switch-to-BYOK** action plan. Supports `--json` and `--fail-on-waste`.
- **`byok_breakeven_sim.py` (Zero-Dep Python CLI)**: Simulates your exact turns/day, context size, and prompt-cache hit rate across Claude Pro/Max/Ultra, Cursor Pro/Ultra, Copilot Pro+, Frontier BYOK, and Two-Tier DeepSeek-V4/Qwen3-Coder routing — showing the exact break-even point where flat-rate beats BYOK (and vice versa).
- **`quota_guard_wrapper.py` (Zero-Dep Python CLI)**: Local JSONL spend ledger & soft/hard budget circuit breaker for BYOK workflows so a runaway agent loop never blows past your monthly cap.
- **`monthly-sub-audit.yml` (GitHub Actions Workflow)**: Automated monthly seat-waste report for solo builders and small engineering teams.
- **4-Module Hands-On Mini-Course**:
  1. The 2026 Subscription-Stacking Trap & Subsidy Ratio Framework
  2. Flat-Rate Subsidy vs. BYOK Break-Even Math (Real Numbers)
  3. 90% Prompt Caching + Two-Tier Routing (DeepSeek V4 / Qwen3 Coder + Frontier)
  4. The 15-Minute Monthly Stack Cleanup & Team Budget Gate
- **Practice Lab**: Realistic `$219/mo` stacked developer setup + 30-day session log so you can run every CLI in 10 seconds.

### Who This Is For
- Solo developers & indie hackers tired of $150–$250/mo AI subscription creep
- Heavy Claude Code / Cursor / Copilot / Cline / Aider users deciding between Max ($100/$200) and BYOK
- Engineering leads auditing overlapping AI developer seats before 2027 budgets lock

### Tags
`ai-coding`, `finops`, `byok`, `claude-code`, `cursor`, `llm`, `python`, `indie-hacker`
