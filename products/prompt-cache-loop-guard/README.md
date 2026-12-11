# Prompt Cache & Agent Loop Guard (Kit + 4-Lesson Mini-Course)

Stop losing 90% of your Anthropic / OpenAI / Gemini prompt-caching savings to invisible prefix bugs — and stop autonomous agent retry loops from burning $50–$250 overnight.

## What's Inside
- **`tools/cache_lint.py`** — Zero-dependency Python CLI that scans Python/JS/TS/prompt files in <0.2s ($0 tokens) for 8 silent prompt-cache killers (`CACHE-001` through `CACHE-008`) and unbounded agent loops.
- **`tools/loop_audit.py`** — Zero-dependency FinOps log auditor that reads JSONL API traces, computes your real Cache Hit Rate %, calculates exact USD wasted vs. an 80% cache baseline, and flags stuck/runaway agent tasks.
- **`sdk/loop_circuit_breaker.py` & `sdk/loop_circuit_breaker.mjs`** — Drop-in zero-dependency Python & Node.js circuit breakers (`AgentBudgetGuard`) enforcing hard caps on turns, USD spend, input tokens, and consecutive identical tool calls.
- **`ci/prompt-cache-guard.yml`** — Ready-to-drop GitHub Actions workflow to block cache-busting PRs automatically.
- **`mini-course/`** — 4 practical lessons covering prefix cache mechanics, the 8 cache killers, agent circuit breakers, and CI FinOps gates.
- **`practice-lab/`** — Intentionally broken prompt builder, reference fix, and realistic 12-turn agent trace JSONL so you can test everything in 60 seconds.

## 60-Second Quickstart
```bash
# 1. Catch cache killers in the broken practice file (exits 1)
python tools/cache_lint.py practice-lab/broken_prompt_builder.py

# 2. Verify the fixed reference passes cleanly (exits 0)
python tools/cache_lint.py practice-lab/fixed_prompt_builder.py

# 3. Audit the sample agent trace for wasted cache spend & runaway loops
python tools/loop_audit.py practice-lab/sample_agent_logs.jsonl

# 4. Watch the circuit breaker halt a stuck retry loop on turn 3
python sdk/loop_circuit_breaker.py
```

## License
MIT License — use freely across unlimited personal and commercial repos.
Built by [TokenCostLab / SysAdminPlaybook](https://tokens.sysadminplaybook.com).
