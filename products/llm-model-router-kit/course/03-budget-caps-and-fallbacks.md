# Lesson 3: Hard Budget Caps & Automatic Tier Downgrades

## Why "Best Effort" Prompts Don't Protect Your Credit Card
Asking an LLM in a system prompt to *"please be concise"* does **not** enforce a token or dollar ceiling.
You need deterministic code outside the model:

1. **Pre-Flight Worst-Case Cost Check:** Before calling the API, calculate `(input_tokens * in_rate) + ((expected_out + max_reasoning_tokens) * out_rate)`.
2. **Automatic Tier Downgrade:** If the worst-case estimate exceeds `budget_usd`, `router.py` automatically steps down from Tier 3 → Tier 2 → Tier 1 and appends `budget_downgrade(...)` to `reasons`.
3. **Provider-Level Reasoning Caps:** Always pass `max_reasoning_tokens` (or provider equivalent like `thinking.budget_tokens` / `reasoning_effort`) explicitly on every API request.

## Exercise
Watch the circuit breaker fire when a Tier 3 task hits a strict `$0.05` cap:
```bash
python router.py --prompt "Debug distributed race condition in payment queue" --files 6 --retries 2 --budget 0.05
```
Notice how `router.py` downgrades safely instead of letting a single call burn `$0.40+`.
