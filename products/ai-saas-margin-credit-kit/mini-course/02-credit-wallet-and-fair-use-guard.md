# Module 2: Designing a Credit Wallet & Fair-Use Circuit Breaker

Raw token counts confuse customers ("what is 140k tokens?"). Pure unlimited plans bankrupt founders. The winning late-2026 pattern is **Unified Credits + Soft Degradation**.

## The 3-Layer Guardrail Pattern
1. **Back-Calculate Credits from Target Margin**:
   - Formula: `max_cogs_usd = plan_price_usd * (1 - target_margin)`
   - Example: On a `$19/mo` plan with a `70%` target gross margin, your hard COGS ceiling is `$5.70` (5,700 internal credits where `1,000 credits = $1.00 COGS`).
2. **Soft Warning at 80% Utilization**:
   - Never hard-block a paying user mid-workflow without warning. At 80% of their credit cap, display an in-app banner and offer a one-click `$10 Top-Up Pack` (which carries an 80% margin).
3. **Graceful Model Downgrade at 100% Cap**:
   - Instead of throwing a `402 Payment Required` brick wall, `credit_guard.ts` returns `action: "downgrade_model"` and routes overflow requests to a `$0.10/$0.50` economy model (`gpt-6-luna` or `claude-haiku-5.5`) until the billing cycle resets or the user tops up.

## Action Step
Wire `evaluateCreditGuard()` from `credit_guard.ts` into your API route handler *before* calling the LLM provider, and reconcile the actual usage webhook immediately after the response streams.
