# Module 3: Surviving the Gemini 2x Flash Cliff & Jan 12 `1.25x` Cache-Write Math

## Why Jan 1 + Jan 12 Compound Quietly

On **January 1, 2027**, `gemini-3.8-flash` and `gemini-3.6-flash` exit promotional pricing:
- Input doubles: `$0.75 -> $1.50` per 1M tokens
- Output doubles: `$3.75 -> $7.50` per 1M tokens
- Context cache storage doubles: `$0.50 -> $1.00` per 1M tokens / hour

Then on **January 12, 2027**, Gemini 4 explicit Prompt Cache writes begin charging **`1.25x` the base input rate**, with a **5-minute minimum billed TTL** (in exchange for `0.05x` — 95% off — cache reads).

## The Break-Even Trap

Suppose you cache a 25,000-token system prompt + codebase summary on a route that only gets **1 call every 10 minutes**:
- Every single call triggers a cold cache write (`1.25x` base input) PLUS 5 minutes of storage billing.
- Zero subsequent calls hit that cache before it expires.
- Result: **You pay ~26% MORE than if you had never turned caching on!**

Use `tools/cache_write_breakeven.py` to test any route before Jan 12:
```bash
# Low traffic route (0 hits inside 5 min) -> LOSING_MONEY
python tools/cache_write_breakeven.py --prefix-tokens 25000 --hits-per-5min 0 --input-rate 1.50

# High reuse route (4 hits inside 5 min) -> PROFITABLE (~68% saved)
python tools/cache_write_breakeven.py --prefix-tokens 25000 --hits-per-5min 4 --input-rate 1.50
```

## 3 Practical Moves to Cut Your Post-Jan-1 Bill by 55%

1. **Split Realtime vs. Async**: Keep interactive user chat on `gpt-6-luna` or `gemini-3-5-flash-lite`; push nightly digests, classification, and SEO generation to **50% Batch API** or **DeepSeek V4 off-peak hours (50% off)**.
2. **Only Enable Explicit Cache Writes Where Reuse >= 2 Hits / 5 Min**: Group background worker jobs by tenant/system-prompt so all jobs sharing a prefix execute back-to-back inside the same 5-minute TTL window.
3. **Never Cache Volatile Timestamps**: Keep dynamic timestamps, request IDs, and user names *after* the cached prefix boundary so you don't pay `1.25x` cache-write penalties on every turn.
