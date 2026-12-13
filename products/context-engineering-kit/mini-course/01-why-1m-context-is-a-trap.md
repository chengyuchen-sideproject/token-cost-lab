# Lesson 1: Why the 1M–10M Token Context Window Is a Trap

In late 2026, frontier models advertise 1M, 2M, and even 10M token context windows. So developers stopped curating what they feed their coding agents and started dumping entire repositories, 4,000-line error logs, and 12 MCP server schemas into a single chat.

Then two things happened at once:
1. **Your bill and latency exploded.** Even with prompt caching, KV-cache memory scales steeply and every turn after a cache miss re-processes tens of thousands of noisy tokens.
2. **Your agent got dumber.** Research and production experience show the exact same pattern: **context is attention competition, not free RAM.** When 80% of the window is stale diffs, failed tool retries, and outdated rules, the model suffers from *Lost-in-the-Middle* dilution and *Context Poisoning*.

## The Mental Shift: From Prompt Engineering to Context Engineering
Treat your LLM context window like an operating system's **L1 working memory**, not a hard drive:
- **Hard drive (durable):** Your repo files, `docs/*.md`, `SPEC.md`, `SESSION_STATE.md`.
- **Working memory (tiny & clean):** Only the ~1,500–4,000 tokens of invariants + the 1–3 files needed for the *current* atomic step.

## Exercise (2 Minutes)
Run the included auditor on your active project right now:
```bash
python context_audit.py audit --root /path/to/your-repo
```
If your always-loaded rules exceed **4,500 tokens**, or contain dynamic timestamps / conflicting directives, you are paying a hidden accuracy and latency tax on every single turn.
