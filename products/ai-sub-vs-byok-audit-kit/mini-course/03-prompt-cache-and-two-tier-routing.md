# Module 3: 90% Prompt Caching + Two-Tier Routing for BYOK Agents

## Why Uncached BYOK Feels Expensive (and How to Fix It)

Most developers who try BYOK (Cline, Aider, OpenCode, or OpenRouter) for a weekend and run back to flat-rate subscriptions make two avoidable mistakes:
1. **Breaking the prompt cache prefix** (injecting dynamic timestamps, random tool order, or switching models mid-session). Without cached reads (90% discount), input cost jumps **10x**.
2. **Using a $8–$10/M flagship model for boilerplate** (renaming variables, writing unit test scaffolding, formatting JSON, generating CRUD endpoints).

## The Two-Tier Routing Split (60–80% Instant Savings)

Route tasks cleanly by complexity:
- **Tier 1 (75–80% of turns — Budget Open-Weight / Flash)**: `deepseek-v4-pro` ($0.28 in / $0.03 cached / $0.85 out) or `qwen3-coder` ($0.15 in / $0.02 cached / $0.60 out)
  - Boilerplate, CSS/UI tweaks, test scaffolding, log parsing, straightforward bug fixes.
- **Tier 2 (20–25% of turns — Frontier)**: `claude-sonnet-5-5` or `claude-fable-5-2` / `gpt-6-2-astra`
  - Architecture design, subtle race conditions, multi-file migrations, security reviews.

## Cache-Preserving Habits Checklist
- Keep your `CLAUDE.md` / `AGENTS.md` / system instructions **static** at the top of the prompt.
- Never inject `datetime.now()` into the system prompt; put timestamps in the *latest* user message only.
- Batch related edits in one session while the 5-minute cache TTL is warm, then `/clear` before switching to an unrelated module.

## Hands-On Exercise
Compare `--cheap-share 0.0` (100% frontier) vs `--cheap-share 0.8` (80% DeepSeek V4) in the simulator:
```bash
python tools/byok_breakeven_sim.py --turns-per-day 60 --cheap-share 0.80
```
