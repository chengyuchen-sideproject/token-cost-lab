# AI PR & Test Slop Guard Kit (v1.0)

**Stop merging 2,400-line AI PRs full of `assert True`, swallowed exceptions, and mock-only unit tests.**

## What's Inside

1. **`tools/slop_guard.py`** — Zero-dependency Python 3.9+ CLI auditor for Python & JS/TS test suites. Scores PRs from **A+ to F** in 0.2 seconds with **$0 API tokens**.
2. **`ci/ai-pr-slop-guard.yml`** — Drop-in GitHub Actions workflow that posts a Markdown Slop Audit table directly on every PR and blocks merges above your threshold.
3. **`hooks/pre-commit-slop-guard.sh`** — Local Git pre-commit hook to catch fake AI tests before `git push`.
4. **`rules/`** — Copy-paste anti-slop contracts for **`CLAUDE.md`**, **`.cursorrules`**, and **`AGENTS.md`** so your coding agent writes real tests from Turn 1.
5. **`mini-course/`** — 4-lesson hands-on field guide on eliminating the AI Code Review Bottleneck.
6. **`practice-lab/`** — Intentionally slop-filled Python & TypeScript test files so you can run the auditor immediately and practice fixing a **Grade F** suite into **Grade A+**.

## 60-Second Quickstart

```bash
# 1. Test the auditor against the included Practice Lab
python tools/slop_guard.py practice-lab/

# 2. Generate a GitHub PR Markdown report
python tools/slop_guard.py practice-lab/ --format markdown

# 3. Enforce as a strict CI gate (exits 1 if Slop Score > 30)
python tools/slop_guard.py tests/ --strict --max-score 30
```

## License

Single-seat / team commercial use permitted inside your own repositories. Redistribution or resale of the kit itself is prohibited.
