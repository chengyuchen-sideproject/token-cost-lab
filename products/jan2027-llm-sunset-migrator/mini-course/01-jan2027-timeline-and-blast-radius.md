# Module 1: The Dec 15 – Jan 14, 2027 LLM Blast Radius & Migration Calendar

## The 4 Hard Deadlines Nobody Put on Their Sprint Board

Most solo developers and engineering teams track major model launches, not deprecation notices buried inside changelog emails. Between **December 15, 2026** and **January 14, 2027**, four structural changes collide:

| Date | Provider | What Breaks or Spikes | Real Impact |
| :--- | :--- | :--- | :--- |
| **Dec 15, 2026** | OpenAI | Self-serve fine-tuning creation closed | Legacy `ft:*` jobs can't be retrained self-serve; move to cached few-shot + routing |
| **Jan 1, 2027** | Google Gemini | `gemini-3.8-flash` & `3.6-flash` promo ends | **2x overnight bill**: `$0.75 -> $1.50` in, `$3.75 -> $7.50` out, `$0.50 -> $1.00/hr` cache storage |
| **Jan 12, 2027** | Google Gemini 4 | Cache writes move to **1.25x** base input + 5-min min TTL | Low-reuse caches (< 2 hits per 5 min) silently *lose* money vs uncached |
| **Jan 14, 2027** | OpenAI | Permanent shutdown of `gpt-4o`, `gpt-4o-mini`, `gpt-4.1`, `gpt-4.1-mini`, `tts-1`, `tts-1-hd` | **Hard 404/410 production outages** in bots, cron scripts, n8n, and GitHub Actions |

## Why Manual `grep` Misses 40% of Production Calls

In real codebases, legacy model names hide in five places people forget to check:
1. `.github/workflows/*.yml` (PR reviewers, release note generators, auto-reply bots)
2. Fallback constants (`DEFAULT_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")`)
3. Audio & voice workers (`tts-1`, `tts-1-hd`, `gpt-4o-audio-preview`)
4. Serverless / cron config files (`wrangler.toml`, `vercel.json`, `docker-compose.yml`)
5. Old fine-tuned model aliases (`ft:gpt-4o-mini-...`)

## 10-Minute Blast-Radius Audit Exercise

Run the included scanner across your workspace:
```bash
python tools/sunset_repo_scanner.py /path/to/your/workspace --monthly-tokens-m 40
```

Triage every finding into 3 buckets:
- **Bucket A (Outage by Jan 14)**: `CRITICAL` OpenAI EOL hits — migrate and shadow-test FIRST.
- **Bucket B (Margin Hit by Jan 1)**: `HIGH` Gemini Flash 2x cliff — route bulk/async workloads to `gemini-3-5-flash-lite`, `gpt-6-luna`, or 50% Batch / DeepSeek V4 off-peak.
- **Bucket C (Immediate Security)**: Any `PLAINTEXT_SECRET_LEAK` hit — rotate key immediately and add trace redaction (Module 4).
