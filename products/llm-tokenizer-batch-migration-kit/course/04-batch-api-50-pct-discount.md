# Lesson 4: Moving Async Workloads to 50% Batch APIs

## The Easiest 50% Discount in AI Engineering
Every major frontier lab offers a **flat 50% discount on both input AND output tokens** for asynchronous Batch API jobs (24-hour SLA, typically completing in 15–90 minutes):
- **OpenAI Batch API**: JSONL file uploaded to `/v1/files`, executed via `/v1/batches`
- **Anthropic Message Batches**: `/v1/messages/batches` (stackable with prompt caching!)
- **Gemini Batch API**: GCS / File API JSONL batch prediction

## Which Workloads Should Move to Batch Today?
Audit your cron jobs and background queues. If a human isn't staring at a spinner waiting for the answer, it belongs in Batch:
- Daily/weekly customer summaries & digests
- SEO metadata, alt-text, and translation pipelines
- Eval suites & synthetic QA grading
- Invoice / receipt / log extraction
- CRM enrichment & ticket tagging

## Stack the Multipliers
When you combine all three lessons:
1. **Payload Slimming**: `-35%` input tokens
2. **Frozen Prompt Cache**: `-90%` on repeated system/few-shot prefix
3. **Batch API**: `-50%` on remaining input + output tokens

**Result**: An `$800/mo` async pipeline routinely drops to **`$180–$260/mo`** with the exact same flagship model.

## Hands-On Exercise
Generate provider-ready Batch JSONL files with cost projections:

```bash
python scripts/batch_api_orchestrator.py examples/sample_records.json --provider openai --model gpt-6.2-sol --out examples/batch_openai.jsonl
python scripts/batch_api_orchestrator.py examples/sample_records.json --provider anthropic --model claude-sonnet-5.5 --out examples/batch_anthropic.jsonl
```
