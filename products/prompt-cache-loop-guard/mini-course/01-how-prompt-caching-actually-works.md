# Lesson 1: How Prefix Prompt Caching Actually Works (Anthropic, OpenAI & Gemini)

## Why Developers Lose 90% of Their Discount Without Knowing
In late 2026, almost every frontier API offers **75%–90% discounts** on cached input tokens:
- **Anthropic (Claude Sonnet / Opus):** Explicit `cache_control: {"type": "ephemeral"}` breakpoints (5-minute or 1-hour TTL). Cache reads cost **0.1x** of base input price (90% off).
- **OpenAI (GPT-5 / Astra / Sol):** Automatic prefix caching once a prompt prefix exceeds **1,024 tokens**, hashed in 128-token blocks.
- **Google Gemini:** Implicit & explicit context caching for large system prompts and documents.

Here is the catch: **every provider uses exact byte-for-byte prefix matching starting at token 0.**

If byte #42 in your system prompt changes (for example, `Current time: 2026-12-11T18:24:01Z`), **every single token after byte #42 misses the cache** — even if the remaining 18,000 tokens of tool schemas and instructions are 100% identical.

## The Golden Ordering Rule
Always structure your request payload from **most static** to **most dynamic**:

```text
[1. Static System Instructions]          <-- Never changes across users/turns
[2. Sorted Tool / Function Schemas]      <-- Deterministic key order
[3. Static Few-Shot Examples / Docs]     <-- Place cache breakpoint HERE
-----------------------------------------
[4. Dynamic RAG / Session Context]       <-- Changes per task
[5. Current Timestamp & User Message]    <-- Changes every turn
```

## Quick Exercise
Open `practice-lab/broken_prompt_builder.py` and run:
```bash
python tools/cache_lint.py practice-lab/broken_prompt_builder.py
```
Count how many HIGH findings are reported before moving to Lesson 2.
