# Lesson 1: The Hidden "Reasoning Tax" Math

## Why Headline Input Prices Lie
In late 2026, most LLM pricing pages advertise cheap input token rates ($0.10–$3.00 per 1M input tokens).
What actually wrecks solo developer and agentic API bills is **Output Token Asymmetry + Hidden Reasoning Tokens**:

1. Output tokens are billed **4x to 10x higher** than input tokens.
2. Reasoning / "Thinking" models generate **2,000 to 15,000 hidden internal tokens** before emitting a 50-token answer.
3. Those hidden thinking tokens are billed at **full output rates**.

### Real Example
- Prompt: *"Fix the missing semicolon in `utils.ts`"* (1,200 input tokens)
- Visible reply: `35 tokens`
- Hidden thinking tokens: `6,400 tokens` on a $75/1M output frontier model
- **Visible reply cost:** `$0.0026`
- **Hidden reasoning tax:** `$0.4800` (**184x more expensive than the visible answer!**)

## Exercise
Run the included auditor on `sample_usage.jsonl`:
```bash
python reasoning_audit.py sample_usage.jsonl
```
Inspect `reasoning_tax_share_pct` and `projected_savings_pct`. Any call with `reasoning_to_visible_ratio >= 4.0` on a routine task is pure margin burn.
