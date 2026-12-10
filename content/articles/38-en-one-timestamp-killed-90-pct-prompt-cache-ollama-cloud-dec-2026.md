# One Innocent Timestamp in My System Prompt Quietly Destroyed 90% of My Prompt Caching Savings

I spent a whole Sunday feeling like a FinOps genius.

I had wired up prompt caching for my coding and content agents—both on cloud APIs (Claude / OpenAI) and locally on Ollama. On paper, my recurring system prompt + tool definitions (~14,000 tokens) should have been cached at a 90% discount on every turn after Turn 1.

Then I checked my API dashboard on Wednesday morning.

**Cache hit rate: 0.4%.**

I stared at the logs for twenty minutes before finding the culprit sitting smugly on **Line 2 of my system prompt**:

```text
You are a senior automation engineer.
Current UTC timestamp: 2026-12-10T09:14:22Z
```

Because prompt caching—whether in Anthropic, OpenAI, or `llama.cpp` / Ollama's implicit KV cache—is **strictly prefix-based**, changing a single character near the top of the prompt invalidates the cached KV state for **every single token that follows it**.

One dynamic timestamp on line 2 turned a $0.04 agent run into a $0.38 agent run—and on local Ollama, forced a painful 11-second full prefill on every single turn.

---

## The 3 Silent Cache Killers Wrecking Agent Bills in Late 2026

Once you start looking for prefix invalidation, you see it everywhere:

1. **Dynamic timestamps or session UUIDs at the top of the system prompt**
   - *Fix:* Put static instructions, coding rules, and immutable tool schemas strictly at the very top. If the agent needs the current date/time, inject it in the **latest user message** (or only include `YYYY-MM-DD` if daily granularity is enough).
2. **Shuffling tool definitions or MCP server lists between turns**
   - *Fix:* Sort your tool JSON keys deterministically and freeze your active tool list per session. Even reordering two tools breaks the prefix hash.
3. **Forgetting Ollama's 5-minute default unload (`keep_alive`)**
   - *Fix:* Running local agents on Ollama? By default it unloads the model and dumps the KV cache after 5 minutes of idle time. Set `keep_alive: "60m"` (or `-1` on a dedicated box) so your agent loop isn't cold-starting on every cron tick.

---

## And Watch Out for "Memory Drift" Right Behind It

The other sneaky bug hitting long-running agents this month is **memory drift**: dumping raw terminal logs or one-off user remarks straight into durable memory.

Three days later, your agent permanently believes *"always skip unit tests to save time"* because you typed that once during a 2 AM hotfix—and now your context window is bloated with stale junk that costs money on every turn.

Keep durable memory small, structured, and TTL-pruned. Summarize old tool outputs instead of stuffing raw 400-line stack traces back into the prompt.

---

## Benchmark Your Actual Token Burn Before Paying $100–$200/mo

With Cursor's $30–$200 tiers, Claude Max/Ultra, and GitHub Copilot's new AI Credits metering ($0.01/credit), it's ridiculously easy to drift from a "$20/mo plan" into a **$150/mo habit** without noticing.

I keep a free, zero-login LLM cost & caching calculator updated for 2026 pricing here:
👉 **TokenCostLab (Free Calculator):** https://tokens.sysadminplaybook.com/

And if you want automated pre-flight budget caps, context-diet scripts, and a hard spend circuit-breaker for your coding agents:
👉 **Agentic Coding Cost Guard Kit ($15):** https://chengyu5.gumroad.com/l/agentic-cost-guard

Have you checked your actual prompt cache hit rate this week? Because mine humbled me fast.
