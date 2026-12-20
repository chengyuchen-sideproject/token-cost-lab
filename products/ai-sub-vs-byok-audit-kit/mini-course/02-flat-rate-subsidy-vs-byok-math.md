# Module 2: Flat-Rate Subsidy vs. BYOK Break-Even Math

## Nominal Per-Token Prices Are Misleading for Coding Agents

When a coding agent runs a 30-turn refactor, it does **not** send 1,000 tokens per turn. It re-sends:
- System prompt + tool schemas (4K–8K tokens)
- Active repository files & diffs (8K–20K tokens)
- Growing conversation history (5K–30K tokens)

That means an average coding-agent turn carries **15K–25K input tokens** and **1K–1.5K output tokens**.

## The Break-Even Reality Check (22 Working Days/Month)

Assume **18,000 input tokens**, **1,200 output tokens**, and **85% prompt cache hit rate** per turn:

| Strategy | Cost / Turn | 20 turns/day | 45 turns/day | 90 turns/day |
|---|---:|---:|---:|---:|
| Frontier BYOK (Sonnet 5.5, 85% cached) | ~$0.0307 | $13.50/mo | $30.38/mo | $60.75/mo |
| Flagship BYOK (Fable 5.2, 85% cached) | ~$0.0818 | $36.00/mo | $81.00/mo | $162.00/mo |
| Two-Tier Router (75% DeepSeek V4 + 25% Sonnet) | ~$0.0094 | $4.13/mo | $9.29/mo | $18.58/mo |
| Pure DeepSeek V4 Pro BYOK (85% cached) | ~$0.0023 | $1.00/mo | $2.26/mo | $4.51/mo |

## Reading Your Break-Even Point

1. **If you run >55 flagship turns/day** (heavy autonomous loops), a **$100 flat-rate Max plan** beats raw flagship API handily — keep **one** primary flat-rate plan.
2. **If you run 10–40 turns/day** (indie hacker / part-time builder / bursty sprints), **BYOK + Prompt Caching** beats a $100 plan by **3x–10x**.
3. **Never pay for two $100+ flat-rate plans simultaneously** unless your `Subsidy Ratio > 1.5x` on *both*.

## Hands-On Exercise
Test your own daily turn volume with `byok_breakeven_sim.py`:
```bash
python tools/byok_breakeven_sim.py --turns-per-day 45 --avg-input-tokens 18000 --avg-output-tokens 1200 --cache-hit-rate 0.85
```
