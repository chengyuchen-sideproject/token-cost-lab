# Lesson 2: Designing a 3-Tier Multi-Model Routing Architecture

## The 100x–500x Price Spread
Using one frontier model for every prompt is like hiring a principal distributed-systems architect to fix typos.
Modern coding harnesses (like Copilot Fusion and lean BYOK setups) route **per turn** across 3 tiers:

| Tier | Typical Rate (In / Out per 1M) | Target Workload | Max Reasoning Cap |
| :--- | :--- | :--- | :---: |
| **Tier 1: Flash / Budget** | `$0.10 / $0.40` | Lint fixes, JSON extraction, log summaries, file search, classification | `0` (Disabled) |
| **Tier 2: Workhorse** | `$2.50 / $10–$15` | Standard feature edits, unit tests, SQL, PR summaries | `1,536 tokens` |
| **Tier 3: Frontier** | `$12–$15 / $60–$75` | Architecture refactors, race conditions, security audits, 2nd+ retries | `4,096 tokens` |

## The 70 / 25 / 5 Rule
In real production repos:
- **70%** of calls belong on Tier 1.
- **25%** of calls belong on Tier 2.
- **5%** of calls truly need Tier 3.

Shifting from 100% Frontier to a 70/25/5 split typically cuts monthly API spend by **68% to 78%** with zero drop in merged code quality.

## Exercise
Test the router CLI on three different prompts:
```bash
python router.py --prompt "Rename variable foo to bar and fix lint" --files 1
python router.py --prompt "Write unit tests for checkout service" --files 3 --retries 1
python router.py --prompt "Debug distributed race condition in payment queue" --files 6 --retries 2 --budget 1.00
```
