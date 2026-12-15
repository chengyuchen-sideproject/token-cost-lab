# Lesson 2: The Payload Compression Playbook (Save 30%–45% Input Tokens)

## Stop Paying Frontier Prices for Braces, Quotes, and Spaces
In typical RAG and agentic SaaS apps, **35%–55% of input tokens are structural noise**:
- Repeated JSON keys (`"created_at"`, `"customer_tier"`, `"ticket_id"`) repeated 50+ times
- 2-space or 4-space indentation
- Decorative Markdown tables (`| --- | --- | --- |`) and triple blank lines

## Transformation 1: JSON Array → Compact Pipe/TSV Table
**Before (pretty JSON — ~48 tokens per row):**
```json
{
  "ticket_id": "TK-1042",
  "customer_tier": "pro",
  "status": "open",
  "monthly_spend_usd": 49
}
```

**After (Compact TSV with single header — ~16 tokens per row):**
```text
ticket_id|customer_tier|status|monthly_spend_usd
TK-1042|pro|open|49
```

LLMs parse pipe-delimited tables with identical accuracy to JSON while cutting input tokens by **40%–55%**.

## Transformation 2: Strip Markdown Chrome Before Sending
Before injecting docs or scraped pages into context:
1. Collapse multiple blank lines to a single newline.
2. Remove horizontal rules (`---`, `***`), HTML comments, and redundant table divider rows.
3. Strip trailing spaces on every line.

## Hands-On Exercise
Compress the sample SaaS ticket dataset and inspect the token savings report:

```bash
python scripts/payload_token_slimmer.py examples/sample_records.json --out examples/sample_records.tsv
```
