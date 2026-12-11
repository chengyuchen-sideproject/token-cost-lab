# Lesson 4: Adversarial Probes & Automated GitHub Actions Merge Gates

## Designing 5-Second Adversarial Probes
For every endpoint, parser, or CLI an AI agent writes, add at least 3 hostile probes to `adversarial_probes`:
1. **Empty / Null Input**: `""`, `"{}"`, `null` — must return a structured error with zero `Traceback` in `stderr`.
2. **Boundary Abuse**: negative quantities, `discount_pct: 150`, `qty: 9999999` — must reject with explicit validation error.
3. **Oversized / Hostile Strings**: 20KB payload or SQL/HTML/path-traversal strings — must fail fast before touching storage.

## Drop-In CI Enforcement
Copy `ci/github-actions-eval-gate.yml` into `.github/workflows/eval-gate.yml`.
On every Pull Request, GitHub Actions will:
1. Run all `behavioral_evals` and `adversarial_probes`
2. Audit `git diff origin/<base>` for assertion tampering and blast-radius violations
3. Print a clean Markdown verdict table and block merging if verdict is `BLOCK`

Zero third-party SaaS fees. Zero flaky LLM judges. 100% deterministic.
