# AI SaaS Margin & Credit Metering Kit (v1.0)

Stop letting 5% of your power users (and hidden reasoning/tool/container bills) wipe out your AI SaaS gross margins.

## What's Inside
1. **`margin_ledger.py`** — Zero-dependency Python per-user cost ledger, credit wallet, fair-use circuit breaker, and cohort margin simulator. Accounts for:
   - Input / Cached Input / Output / Hidden Reasoning Tokens
   - Web Search Tool calls ($10–$25/1k calls) & Container minutes ($0.03–$1.92/20 min)
   - Regional Data Residency Multipliers (e.g., Anthropic 1.1x US-only `inference_geo`)
   - Jan 2027 Promo-Cliff 2x Price Stress Test (`--cliff-test`)
2. **`credit_guard.ts`** — Drop-in TypeScript / Next.js / Cloudflare Workers middleware that downgrades heavy users to an economy fallback model or triggers a credit top-up before your margin goes negative.
3. **`test_margin_ledger.py`** — Full unit test suite so you can verify your own custom rate cards before deploying.
4. **`mini-course/`** — 3 concise tactical playbooks:
   - `01-why-flat-rate-ai-saas-broke.md`
   - `02-credit-wallet-and-fair-use-guard.md`
   - `03-migrating-users-without-churn.md`

## Quick Start (60 Seconds)
```bash
# 1. Run unit tests
python -m unittest test_margin_ledger.py -v

# 2. Simulate how 10 flat-rate power users destroy a $19/mo SaaS
python margin_ledger.py --simulate

# 3. Stress-test your margins for the Jan 2027 2x Flash pricing shift
python margin_ledger.py --cliff-test
```

## Integrating Credit Guard in Python
```python
from margin_ledger import CreditGuard, UsageEvent, CircuitBreakerTripped

guard = CreditGuard()
# Guarantee >= 70% gross margin on a $19/mo plan (hard COGS cap = $5.70)
guard.register_user("user_42", plan_price_usd=19.0, target_margin=0.70)

try:
    receipt = guard.meter_event(
        UsageEvent(
            user_id="user_42",
            model_key="gpt-6.2-sol",
            input_tokens=4000,
            cached_input_tokens=2000,
            output_tokens=800,
            reasoning_tokens=400,
            web_search_calls=1,
        )
    )
    print(receipt)
except CircuitBreakerTripped:
    # Route to economy model (e.g. gpt-6-luna) or prompt for top-up pack
    pass
```

Built by **TokenCostLab / SysAdminPlaybook** (`https://tokens.sysadminplaybook.com`).
