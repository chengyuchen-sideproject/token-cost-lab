# 2026 Late-Year LLM Cost & Agent Guard — Free Starter Kit ($0)

Thank you for downloading the free starter pack from **TokenCostLab by SysAdminPlaybook**!

## 1. The Dec 2026 / Jan 2027 LLM API Cost Cheat Sheet
| Model | Input / 1M | Output / 1M | Watch Out For |
|---|---:|---:|---|
| **GPT-6 Luna** | $0.10 | $0.50 | Best ultra-budget workhorse ($0.01 cached) |
| **Claude Haiku 5.5** | $0.10 | $0.50 | Scales up past 100K context |
| **Gemini 3.5 Flash-Lite** | $0.25 | $1.50 | Safe fallback after Jan 1 Flash hike |
| **Gemini 3.8 Flash** | $0.75 -> **$1.50** | $3.75 -> **$7.50** | **DOUBLES Jan 1, 2027!** |
| **Claude Sonnet 5.5** | $2.00 | $10.00 | Cache read = 0.05x; US geo = 1.1x |
| **Gemini 4 Carbon/Argon** | $4.00 | $20.00 | Thinking tokens billed as output |
| **Claude Opus 5.5** | $4.00 | $20.00 | 50% off via Batch API |
| **GPT-6.2 Astra / Fable 5.2** | $8.00-$10.00 | $40.00-$50.00 | Never use for routine routing/formatting |

**Interactive Free 19-Model Calculator**: https://tokens.sysadminplaybook.com

---

## 2. 5-Minute Agent Cost & Safety Checklist
1. **Freeze your system prompt prefix**: Remove timestamps / random UUIDs from line 1 so you keep 90% prompt cache hits.
2. **Move async jobs to 50% Batch API**: OpenAI, Anthropic, and Gemini all offer a flat 50% discount for non-realtime queues.
3. **Cap RAG retries**: Agents stuck in retrieval stutter silently call `search_docs()` 10-15 times while returning `200 OK`. Run `rag_loop_check.py` (included in this ZIP) on your JSONL logs.
4. **Never write untrusted web/MCP output to long-term memory**: Enforce provenance trust tiers before `upsert()`.
5. **Kill duplicate coding subs**: One primary agent harness + BYOK routing beats paying $200-$600/mo across overlapping seats.

---

## 3. Exclusive 50% OFF Subscriber Coupon (`LAUNCH50`)
Want the full production Python modules, 5-lesson playbooks, and runnable test suites?
Use code **`LAUNCH50`** for **50% OFF** (drops $19 kits down to **$9.50**):

- **Agent Memory Guard & OpenTelemetry Trace Kit ($19 -> $9.50)**:
  https://chengyu5.gumroad.com/l/agent-memory-otel-kit/LAUNCH50
- **LLM Tokenizer Tax & Batch API Cost-Cut Kit ($19 -> $9.50)**:
  https://chengyu5.gumroad.com/l/llm-tokenizer-batch-kit/LAUNCH50
- **AI SaaS Margin & Credit Metering Kit ($19 -> $9.50)**:
  https://chengyu5.gumroad.com/l/ai-saas-margin-credit-kit/LAUNCH50
- **All-Access Builder Vault (Every Kit Included)**:
  https://chengyu5.gumroad.com/l/all-access-builder-vault
