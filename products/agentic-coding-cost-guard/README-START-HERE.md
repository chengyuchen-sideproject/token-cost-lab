# Agentic Coding Cost Guard & Context Diet Kit (v1.0)
# 代理式寫碼省錢防線與 Context 瘦身工具包（中英雙語版）

Thank you for picking up the **Agentic Coding Cost Guard Kit**!
Everything in this kit is zero-dependency, battle-tested on real late-2026 coding loops (Claude Code, Cursor / Grok Build, Windsurf, Cline, Antigravity), and designed to cut your monthly AI coding overages by **40%–70%** on Day 1.

---

## 📦 What's Inside / 內含檔案總覽

1. **`01-agentic-context-diet-playbook.md`**
   - The exact math behind why a "$20/mo coding plan" turns into a **$150–$250/mo overage bill**.
   - Trajectory Reduction ("AgentDiet"), Thinking-Token guardrails, Prompt Caching architecture, and Smart-First vs. Escalation routing.
2. **`02-drop-in-agent-rules/`**
   - `CLAUDE.md` — Drop into your repo root for Claude Code.
   - `.cursorrules` — Drop into your repo root for Cursor / Grok Build.
   - `.clinerules` — Drop into your repo root for Cline / Roo Code.
   - Enforces strict diff discipline, compressed tool output, and cache-friendly repo maps.
3. **`03-scripts/token_bleed_auditor.py`**
   - Zero-dependency Python 3 script.
   - Scans your repository for context-bloat landmines (unignored `dist/`, lockfiles, giant JSON/CSV fixtures, minified bundles), calculates wasted input tokens per turn and estimated monthly USD bleed across frontier models, and optionally writes clean `.claudeignore` and `.cursorignore` files (`--write-ignores`).
4. **`03-scripts/test_output_compressor.py`**
   - Zero-dependency Python 3 wrapper.
   - Pipes `pytest`, `jest`, `vitest`, `npm test`, `go test`, or `cargo test` output and strips passing noise + repetitive stack frames down to compact failure summaries — cutting test-fix loop token bloat by **70%–90%**.
5. **`04-agent-budget-tracker.csv`**
   - Import directly into Notion, Google Sheets, or Excel to track per-tool spend (Claude Code, Grok Build / Cursor, GitHub Copilot, OpenRouter BYOK), overage alerts, and monthly ROI.

---

## ⚡ 5-Minute Quickstart / 5 分鐘極速上手

### Step 1: Audit Your Repo for Token Bleed
```bash
python 03-scripts/token_bleed_auditor.py /path/to/your/repo
```
To automatically generate optimized `.claudeignore` and `.cursorignore` files:
```bash
python 03-scripts/token_bleed_auditor.py /path/to/your/repo --write-ignores
```

### Step 2: Drop In Your Agent Rules
Copy the matching file from `02-drop-in-agent-rules/` (`CLAUDE.md`, `.cursorrules`, or `.clinerules`) into your project root. Keep it static at the top of your context so prompt caching hits 80–90% of turns.

### Step 3: Compress Test Output in Agent Loops
Instead of letting your coding agent run raw `pytest` or `npm test` (which dumps 4,000+ tokens of passing logs into every turn), tell it to run:
```bash
python 03-scripts/test_output_compressor.py -- pytest
# or
python 03-scripts/test_output_compressor.py -- npm test
```

### Step 4: Track Your Monthly Spend
Import `04-agent-budget-tracker.csv` into Notion or Google Sheets and set your hard monthly cap before you hit rolling-window overages.

---

Questions or updates? Check [TokenCostLab](https://tokens.sysadminplaybook.com/) for live 2026 LLM API pricing & calculators.
