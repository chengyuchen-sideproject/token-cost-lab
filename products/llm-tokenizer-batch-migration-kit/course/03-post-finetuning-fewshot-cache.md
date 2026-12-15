# Lesson 3: Replacing Paused Self-Serve Fine-Tuning with Frozen Few-Shot Caching

## What Happened on December 15, 2026
OpenAI paused new self-serve fine-tuning submissions on December 15, 2026. For solo developers and SMB teams, this exposed a hidden risk: **fine-tuned weights lock you to one vendor and break every time a new base model ships**.

## The Superior Replacement: Frozen Few-Shot Prefix + 90% Prompt Cache
Instead of fine-tuning for formatting, tone, or classification rules:
1. Keep **8–12 golden input/output examples** inside a static `SYSTEM_PREFIX` file in Git.
2. **Freeze every byte** of that prefix:
   - NO `datetime.now()` timestamps
   - NO user IDs or session UUIDs
   - NO dynamic RAG chunks inserted *before* the few-shot examples
3. Place all dynamic per-request variables strictly at the **end** of the user message.

## Why This Wins on Both Cost and Speed
- **Prompt Cache Read Discount**: 90%–97.5% off cached input tokens across OpenAI, Anthropic, and Gemini.
- **Zero Retraining Delay**: Updating your output schema takes 30 seconds in Git instead of waiting hours for a training job.
- **Model Portability**: Switch between GPT-6.2 Sol, Claude Sonnet 5.5, and Gemini 4 Carbon in one config line.

## Golden Prefix Template
```text
[STATIC SYSTEM RULES — NEVER MUTATE PER REQUEST]
You are a strict support-ticket classifier. Output ONLY valid minified JSON matching:
{"category":"billing|bug|feature","urgency":1-5,"summary":"<=15 words"}

[STATIC FEW-SHOT EXAMPLES]
Input: "My card was charged twice for December"
Output: {"category":"billing","urgency":5,"summary":"Duplicate December card charge"}
... (add 7-11 more edge cases here) ...
```
