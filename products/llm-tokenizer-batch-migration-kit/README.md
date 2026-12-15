# LLM Tokenizer Tax & Batch API Cost-Cut Kit (v1.0)

Cut your late-2026 / 2027 LLM API bills by **30%–50%** without downgrading model quality.

Built specifically for the two biggest late-2026 billing shocks:
1. **The Silent 30% Tokenizer Tax**: Flat list prices (`$2/$10`) hiding 25%–35% higher token counts on CJK, non-English, and JSON-heavy payloads.
2. **Post Fine-Tuning Migration & 50% Batch APIs**: Replacing paused self-serve fine-tuning jobs (OpenAI Dec 15, 2026) and expensive synchronous calls with **Frozen Few-Shot Prompt Caching + 50% Batch APIs** (OpenAI, Anthropic Message Batches, Gemini Batch).

---

## What's Inside

### 5-Lesson Mini-Course (`course/`)
1. `01-tokenizer-tax-diagnosis.md` — Measuring real token inflation across English, CJK, code, and JSON.
2. `02-payload-compression-playbook.md` — Cutting 30%–45% input tokens via JSON-to-Compact-TSV and Markdown stripping.
3. `03-post-finetuning-fewshot-cache.md` — Replacing self-serve fine-tuning with Git-versioned Frozen Few-Shot Prefixes (90% cache hit rate).
4. `04-batch-api-50-pct-discount.md` — Moving async workloads to 50% Batch APIs across OpenAI, Anthropic, and Gemini.
5. `05-jan-2027-migration-checklist.md` — Surviving the Jan 1, 2027 2x Flash promo cliff + production rollout checklist.

### Zero-Dependency Python Tools (`scripts/` — Python 3.9+, stdlib only)
- `tokenizer_tax_auditor.py` — Scans any folder or file and outputs cross-provider effective token estimates, CJK/JSON bloat warnings, and monthly cost comparisons (Sync vs Batch).
- `payload_token_slimmer.py` — Compresses bloated JSON arrays into compact pipe/TSV tables and strips noisy Markdown/whitespace, printing exact character & estimated token savings.
- `batch_api_orchestrator.py` — Generates provider-ready JSONL batch payloads for OpenAI (`/v1/responses` or `/v1/chat/completions`), Anthropic Message Batches, or Gemini Batch with automatic chunking and 50% cost projections.

### Practice Examples (`examples/`)
- `sample_records.json` — Realistic 12-item SaaS ticket JSON payload to test `payload_token_slimmer.py`.
- `sample_prompt_zh_en.md` — Mixed Traditional Chinese + English + Markdown prompt to test `tokenizer_tax_auditor.py`.

---

## Quick Start (60 Seconds)

```bash
# 1. Audit your prompt/data folder for Tokenizer Tax & Batch savings
python scripts/tokenizer_tax_auditor.py examples/ --calls-per-day 2000

# 2. Slim a bloated JSON payload into compact TSV (saves ~35-45% tokens)
python scripts/payload_token_slimmer.py examples/sample_records.json --out examples/slimmed_records.tsv

# 3. Generate a 50%-off OpenAI / Anthropic Batch JSONL file
python scripts/batch_api_orchestrator.py examples/sample_records.json --provider openai --model gpt-6.2-sol --out batch_openai.jsonl
```

---

## License & Support
MIT License for all scripts and templates — use freely in unlimited personal and commercial SaaS projects.
Live 19-model pricing calculator: https://tokens.sysadminplaybook.com
