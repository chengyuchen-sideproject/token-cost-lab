# Lesson 1: Diagnosing the Silent 30% Tokenizer Tax

## Why Your Bill Went Up When List Prices Didn't
When comparing LLM APIs, 90% of teams look only at the **$/1M tokens** rate card.
In late 2026, that table lies if your workload contains:
- Non-English text (Traditional Chinese, Japanese, Korean, Thai, etc.)
- Pretty-printed JSON or YAML configs
- Mixed code + natural language logs

Newer tokenizer families (such as Anthropic's Opus 4.7+ / 5.5 generation) can segment CJK and punctuation-heavy strings into **25%–35% more tokens** than legacy or o200k-style tokenizers.

## Real-World Effective Price Formula
Never compare raw list prices. Always compute **Effective Cost per 1,000 Requests**:

```
Effective Cost = (Raw Chars / Chars_Per_Token_For_Provider) * (Price_Per_1M / 1,000,000) * Requests
```

| Payload Type | English Prose | CJK (zh-TW / ja) | Pretty JSON |
| :--- | :--- | :--- | :--- |
| Standard o200k-style | ~4.0 chars/tok | ~1.5 chars/tok | ~3.2 chars/tok |
| High-split 2026 Tokenizer | ~3.7 chars/tok | ~1.05 chars/tok (+30% tokens) | ~2.5 chars/tok (+28% tokens) |

## Hands-On Exercise
Run the included auditor against the sample mixed-language folder:

```bash
python scripts/tokenizer_tax_auditor.py examples/ --calls-per-day 5000
```

Look at the **CJK/JSON Bloat Multiplier** column. Any file flagged above `1.20x` is an immediate candidate for Lesson 2's compression pipeline.
