# Lesson 5: Pre-2027 Migration & Cost-Protection Checklist

Before January 1, 2027 hits (when Gemini Flash promotional pricing doubles from `$0.75/$3.75` to `$1.50/$7.50`), run this 15-minute production checklist:

## 1. Tokenizer Audit
- [ ] Run `tokenizer_tax_auditor.py` on your top 5 highest-volume prompt templates.
- [ ] Flag any template with >20% CJK characters or pretty-printed JSON.

## 2. Payload Compression
- [ ] Convert repeated JSON object arrays in prompts to Compact Pipe/TSV via `payload_token_slimmer.py`.
- [ ] Strip redundant Markdown borders and whitespace from RAG chunks before indexing.

## 3. Cache Hygiene
- [ ] Move timestamps, request IDs, and user names out of the system prompt.
- [ ] Verify >75% `cached_tokens` hit rate in provider response metadata.

## 4. Batch Migration
- [ ] List all cron/queue jobs with SLA > 10 minutes.
- [ ] Migrate top 3 highest-spend background jobs to 50% Batch API using `batch_api_orchestrator.py`.

## 5. Jan 2027 Price Cliff Stress-Test
- [ ] Re-run unit economics assuming 2x Flash pricing (`$1.50/$7.50`).
- [ ] Route simple classification/formatting to `$0.10/$0.50` lightweight models (GPT-6 Luna, Claude Haiku 5.5).
- [ ] Benchmark live rates anytime at https://tokens.sysadminplaybook.com
