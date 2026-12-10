# Lesson 04: 3-Stage Team Rollout Playbook

## Week 1: Shadow Mode (Zero Friction)
Add `ci/ai-pr-slop-guard.yml` **without** the `--strict` flag. Let the bot post Markdown audit tables on PRs so the team sees their real baseline Slop Score.

## Week 2: Soft Gate (`--max-score 40`)
Turn on `--strict --max-score 40` to block only egregious slop (`assert True`, swallowed exceptions, heavy mock theater) while existing legacy test files stay untouched.

## Week 3: Strict Gate (`--max-score 20`) + Pre-Commit Hook
Enable `hooks/pre-commit-slop-guard.sh` locally and tighten CI to `--max-score 20`.

## Graduation Lab
Open `practice-lab/test_checkout_slop.py` and `practice-lab/billing_slop.test.ts`, replace every slop anti-pattern with real behavioral assertions, and re-run:
```bash
python tools/slop_guard.py practice-lab/ --strict --max-score 10
```
Once it prints **Grade A+ (0/100) — PASS**, you're ready to deploy to production repos!
