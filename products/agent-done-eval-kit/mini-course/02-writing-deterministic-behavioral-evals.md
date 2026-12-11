# Lesson 2: Writing Deterministic Behavioral Evals in 5 Minutes

Unlike LLM-as-a-Judge evals (which are slow, non-deterministic, and cost extra tokens), **Behavioral Contract Evals** execute your real code or CLI as a black box and check exact exit codes, stdout/stderr, and JSON fields.

## Anatomy of a Contract Check (`eval_suite.sample.json`)
```json
{
  "name": "happy_path_decimal_precision",
  "cmd": ["python", "practice-lab/fixed_checkout.py"],
  "stdin": "{\"items\":[{\"price\":\"0.10\",\"qty\":1},{\"price\":\"0.20\",\"qty\":1}],\"discount_pct\":0}",
  "expect": {
    "exit_code": 0,
    "json_fields": {
      "ok": true,
      "subtotal": "0.30",
      "total": "0.30"
    }
  }
}
```

## Hands-On Exercise
1. Run the suite against the fixed implementation:
   ```bash
   python eval_gate.py run --suite eval_suite.sample.json
   ```
2. Temporarily point `eval_suite.sample.json` to `practice-lab/broken_checkout.py` and re-run.
   Notice how the float bug (`0.30000000000000004`), negative quantity exploit, and empty-payload crash are caught immediately in <150ms with zero LLM tokens spent.

Next: Open `03-catching-silent-regressions-and-assertion-tampering.md`.
