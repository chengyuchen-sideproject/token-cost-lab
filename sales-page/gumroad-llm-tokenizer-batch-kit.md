# Gumroad Listing Copy — LLM Tokenizer Tax & Batch API Cost-Cut Kit ($19)

- **Suggested URL slug**: `llm-tokenizer-batch-kit` (`https://chengyu5.gumroad.com/l/llm-tokenizer-batch-kit`)
- **Price**: `$19` (Intro launch price; regular `$29`)
- **Cover Image**: `dist/cover-llm-tokenizer-batch-kit.jpg`
- **Download File**: `dist/llm-tokenizer-batch-migration-kit-v1.0.zip`

---

## Title
**LLM Tokenizer Tax & Batch API Cost-Cut Kit (5-Lesson Mini-Course + Zero-Dep Python Scripts)**

## Short Summary
Cut your late-2026 / 2027 LLM API bills by **30%–50%** without downgrading models. Audit the silent 30% CJK/JSON Tokenizer Tax, compress bloated payloads, replace paused OpenAI self-serve fine-tuning with Frozen Few-Shot Prompt Caching, and migrate async jobs to 50% Batch APIs.

## Description
Your AI vendor's pricing page says **"No price hike"**—yet your December 2026 invoice jumped 30%.

Why? Two late-2026 billing shocks hit solo developers and SaaS teams at the exact same time:
1. **The Silent 30% Tokenizer Tax**: Newer tokenizer families slice CJK (Chinese/Japanese/Korean), mixed code, and pretty-printed JSON into **25%–35% more tokens** at the exact same list price.
2. **OpenAI Paused Self-Serve Fine-Tuning (Dec 15, 2026) + Jan 1, 2027 2x Flash Cliff**: Teams still running synchronous calls or legacy fine-tunes are overpaying by 2x–4x compared to **Frozen Few-Shot Prompt Caching + 50% Batch APIs**.

### What You Get Inside (Instant ZIP Download)
- **5-Lesson Practical Mini-Course (`course/`)**:
  1. Diagnosing the 30% Tokenizer Tax (real effective cost math across o200k vs Claude 5.5 vs Gemini 4)
  2. Payload Compression Playbook (JSON-to-Compact-TSV + Markdown chrome stripping for 30%–45% savings)
  3. Post-Fine-Tuning Architecture (Frozen Few-Shot Prefixes for 90%+ prompt cache hit rates)
  4. 50% Batch API Migration Guide (OpenAI, Anthropic Message Batches, Gemini Batch)
  5. Pre-2027 Migration & 2x Flash Price Cliff Checklist
- **3 Zero-Dependency Python 3.9+ Production Scripts (`scripts/`)**:
  - `tokenizer_tax_auditor.py` — Scans your prompts/JSON folder, flags high-bloat files, and calculates Sync vs. 50% Batch monthly spend across 6 late-2026 models.
  - `payload_token_slimmer.py` — Converts bloated JSON arrays into compact pipe-delimited tables and strips noisy Markdown, reporting exact character & token savings.
  - `batch_api_orchestrator.py` — Generates provider-ready Batch API JSONL payloads for OpenAI, Anthropic (with `cache_control: ephemeral`), and Gemini with automatic cost projections.
- **Practice Datasets (`examples/`)**: Realistic mixed zh-TW/English prompt + SaaS ticket JSON payload so you can test every script in 60 seconds.

### MIT License
Drop the scripts straight into unlimited personal, client, or commercial SaaS repos. Zero external pip dependencies.
