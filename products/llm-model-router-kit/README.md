# LLM Multi-Model Router & Reasoning Tax Guard Kit (v1.0)

**Zero-dependency Python 3.9+ toolkit + 4-lesson mini-course to cut AI API bills by 68–75% using 3-tier dynamic routing and hidden reasoning-token caps.**

## What's Included
- `router.py` — Zero-dependency 3-tier task router (Tier 1 Flash → Tier 2 Workhorse → Tier 3 Frontier) with automatic budget downgrade circuit breaker.
- `reasoning_audit.py` — Audits OpenAI / Anthropic / Gemini / OpenRouter JSONL logs to expose hidden reasoning/thinking token multipliers and simulate routing savings.
- `routing_rules.json` — Pre-tuned December 2026 3-tier model catalog and complexity scoring weights (editable JSON).
- `sample_usage.jsonl` — Realistic 5-call log sample to test the auditor immediately.
- `test_router.py` — Automated `unittest` suite verifying routing tiers, budget downgrades, and tax detection.
- `course/` — 4-lesson practical FinOps mini-course (`01` through `04`).

## Quick Start
```bash
# 1. Run unit tests
python test_router.py

# 2. Audit sample API logs for hidden reasoning token tax
python reasoning_audit.py sample_usage.jsonl

# 3. Route a task dynamically with a $0.25 budget cap
python router.py --prompt "Fix lint typo and rename helper" --files 1
python router.py --prompt "Debug distributed race condition" --files 6 --retries 2 --budget 1.00
```

Built by [TokenCostLab](https://tokens.sysadminplaybook.com/).
