# Module 1: Why Flat-Rate & Freemium AI SaaS Broke in Late 2026

In traditional CRUD SaaS, your heaviest user cost you $0.08/month in database rows. In agentic AI SaaS, a single power user on a `$19/mo Unlimited` tier can burn **$180–$400 in API COGS** before your Stripe payout even clears.

## The Four Silent Margin Killers
1. **Hidden Reasoning Tokens**: Frontier models (GPT-6.2 Astra at $40/1M output, Gemini 4 Argon at $20/1M output) bill internal chain-of-thought tokens at full output rates. A user sees a 300-token answer; your invoice shows 6,000 billed tokens.
2. **Non-Token Tool & Container Fees**: Web search tool calls ($10–$25 per 1k calls plus search content tokens) and sandboxed code interpreter containers ($0.03–$1.92 per 20-minute session) rarely show up in naive `prompt_tokens + completion_tokens` loggers.
3. **Regional Geo Multipliers**: Turning on strict US-only inference residency adds a flat **1.1x multiplier** across every token category.
4. **Promotional Pricing Cliffs**: Introductory Flash discounts (e.g., $0.75/$3.75 in Dec 2026 normalizing to $1.50/$7.50 in Jan 2027) silently double your free-tier burn overnight if you don't stress-test ahead of time.

## Action Step
Run `python margin_ledger.py --simulate` and plug in your actual monthly user cohorts. If your top 5% cohort has a negative `net_usd`, flat-rate pricing is subsidizing your most expensive users out of your own pocket.
