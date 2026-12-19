# Jan 2027 LLM Sunset & Price-Cliff Migration Kit (v1.0)

**Audit deprecated OpenAI models (`gpt-4o`, `gpt-4.1`, `tts-1`), Gemini 2x price cliffs (`gemini-3.8-flash`), Gemini 4 `1.25x` cache-write traps, and plaintext AI keys leaked into LLM traces — in 5 seconds with zero external dependencies.**

---

## Why This Kit Exists (The 4-Week Deadlines)

1. **Dec 15, 2026 (Already Live):** OpenAI closed self-serve fine-tuning creation. Legacy `ft:*` jobs need a prompt-cached + routed fallback path.
2. **Jan 1, 2027:** Gemini 3.8 Flash & 3.6 Flash promotional rates expire and **double overnight** (`$0.75 -> $1.50` input, `$3.75 -> $7.50` output, `$0.50 -> $1.00/hr` cache storage).
3. **Jan 12, 2027:** Gemini 4 Prompt Cache writes move to **`1.25x` base input** with a minimum 5-minute TTL. Short-lived cache writes with fewer than 2 hits now *lose* money.
4. **Jan 14, 2027:** OpenAI permanently shuts down **`gpt-4o`, `gpt-4o-mini`, `gpt-4.1`, `gpt-4.1-mini`, `tts-1`, and `tts-1-hd`**. Hardcoded strings in cron jobs, bots, or GitHub Actions will throw hard 404/410 production outages.
5. **PostHog Dec 2026 Breach Lesson:** 329 plaintext AI provider keys were harvested directly from LLM observability traces & MCP logs. Scanning your repos and trace logs before migrating closes both outage risk and credential exposure in one pass.

---

## 60-Second Quickstart (Zero Dependencies — Python 3.9+)

### 1. Run the Scanner on the Included Practice Lab
```bash
python tools/sunset_repo_scanner.py practice-lab --monthly-tokens-m 40
```
You will immediately see:
- **CRITICAL Jan 14 EOL hits** (`gpt-4o-mini`, `gpt-4.1`, `tts-1`) with exact file:line and drop-in replacements
- **HIGH Jan 1 2x Cliff hits** (`gemini-3.8-flash`) with projected monthly cost increase
- **CRITICAL Security hits** (synthetic plaintext `sk-proj-...` and `sk-ant-...` keys caught inside `sample_llm_traces.jsonl`)

### 2. Run on Your Own Codebase
```bash
python tools/sunset_repo_scanner.py /path/to/your/repo --fail-on-critical --fail-on-secret
```

### 3. Check If Gemini 4 `1.25x` Cache Writes Actually Save Money
```bash
python tools/cache_write_breakeven.py --prefix-tokens 25000 --hits-per-5min 3 --input-rate 2.00
```

### 4. Validate Replacement Model Parity Before Cutover
```bash
python tools/shadow_migrator.py practice-lab/golden_evals.jsonl
```

### 5. Lock Down Future PRs in CI
Copy `ci/jan2027-sunset-gate.yml` into `.github/workflows/` and copy `tools/sunset_repo_scanner.py` into `scripts/`.

---

## What's Inside

- `tools/sunset_repo_scanner.py` — Zero-dep codebase & JSONL trace scanner for Jan 2027 EOL models, 2x price cliffs, `ft:*` fine-tunes, short cache TTLs, and leaked AI provider keys.
- `tools/cache_write_breakeven.py` — Break-even & monthly savings calculator for Jan 12 Gemini 4 `1.25x` cache writes + DeepSeek V4 50% off-peak / Batch API routing.
- `tools/shadow_migrator.py` — Dry-run & JSON-schema parity checker for zero-downtime `gpt-4o`/`gpt-4.1` cutovers.
- `ci/jan2027-sunset-gate.yml` — Drop-in GitHub Actions PR gate.
- `mini-course/` — 4 concise, battle-tested modules covering deadlines, drop-in migration matrices, cache math, and trace redaction middleware.
- `practice-lab/` — Sample legacy repo + synthetic leaked trace log + golden eval fixtures.

Questions or updates? Visit **https://tokens.sysadminplaybook.com/**.
