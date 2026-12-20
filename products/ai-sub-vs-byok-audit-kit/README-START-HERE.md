# AI Dev Subscription vs. BYOK Break-Even & Quota Audit Kit

Stop guessing whether you're extracting $500 of subsidized tokens from a $100 plan — or silently burning $180/mo on stacked, overlapping AI coding subscriptions.

This kit gives you **3 zero-dependency Python 3.9+ CLIs**, a **4-module practical mini-course**, a **ready-to-run practice lab**, and a **GitHub Actions monthly budget gate** so you can audit your AI dev stack in 5 minutes and cut wasted spend by 50–75%.

---

## 2-Minute Quickstart (Run on the Practice Lab)

Requires only **Python 3.9+** (zero `pip install` needed).

### 1. Audit a Stacked $219/mo AI Dev Setup
```bash
python tools/sub_stack_auditor.py \
  --subs practice-lab/subscriptions.json \
  --sessions practice-lab/sessions.jsonl
```
Add `--json` for machine-readable output or `--fail-on-waste 60` in CI to flag accounts wasting more than $60/mo.

### 2. Simulate Flat-Rate vs. BYOK Break-Even Turns/Day
```bash
python tools/byok_breakeven_sim.py \
  --turns-per-day 45 \
  --avg-input-tokens 18000 \
  --avg-output-tokens 1200 \
  --cache-hit-rate 0.85 \
  --days 22
```
Compares Claude Pro ($20) / Max ($100) / Ultra ($200), Cursor Pro ($20) / Ultra ($200), Copilot Pro+ ($39), Frontier BYOK (with & without 90% prompt caching), and Two-Tier DeepSeek-V4 / Qwen3-Coder routing.

### 3. Enforce a Local BYOK Spend Circuit Breaker
```bash
python tools/quota_guard_wrapper.py \
  --ledger practice-lab/demo_ledger.jsonl \
  --daily-cap 8.00 \
  --monthly-cap 60.00 \
  --log-call --model deepseek-v4-pro --input-tokens 25000 --cached-tokens 20000 --output-tokens 1800 --project my-saas
```
Logs every BYOK call to a local JSONL ledger and returns exit code `2` (hard stop) when a runaway agent loop threatens your daily or monthly budget.

---

## What's Inside

```text
ai-sub-vs-byok-audit-kit/
├── README-START-HERE.md
├── GUMROAD-LISTING.md
├── tools/
│   ├── sub_stack_auditor.py      # Subsidy Ratio, seat overlap & Keep/Downgrade/BYOK plan
│   ├── byok_breakeven_sim.py     # Flat-rate vs. BYOK + Prompt Cache + Two-Tier router math
│   └── quota_guard_wrapper.py    # Local JSONL spend ledger & daily/monthly circuit breaker
├── mini-course/
│   ├── 01-subscription-stacking-trap-2026.md
│   ├── 02-flat-rate-subsidy-vs-byok-math.md
│   ├── 03-prompt-cache-and-two-tier-routing.md
│   └── 04-30-day-stack-cleanup-and-team-budget-gate.md
├── practice-lab/
│   ├── subscriptions.json        # Realistic $219/mo stacked solo-dev subscriptions
│   ├── sessions.jsonl            # 30-day multi-tool agent session log
│   └── team_budget_policy.json   # Sample team FinOps seat-waste policy
└── ci/
    └── monthly-sub-audit.yml     # Automated monthly GitHub Actions subscription audit
```

---

## Live Token Pricing Calculator
Compare 19+ live LLM API rates anytime at [TokenCostLab](https://tokens.sysadminplaybook.com/).
