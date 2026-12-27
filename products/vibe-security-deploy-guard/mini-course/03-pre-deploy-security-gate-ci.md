# Lesson 3: Building a $0 Pre-Deploy Security Gate in GitHub Actions

## Why CI Beats Discipline

Solo builders ship late at night. You will forget to run a manual checklist right before a hotfix. A 20-line GitHub Actions workflow runs on every pull request and push to `main` for **$0/month**.

## How the Gate Works

1. **`vibe_sec_audit.py`** scans all source files (`.py`, `.js`, `.ts`, `.jsx`, `.tsx`, `.mjs`, `.cjs`, `.env.example`, `.yml`) using deterministic regex & structural rules.
2. **`dep_slopsquat_guard.py`** inspects `package.json` and `requirements.txt` for floating versions, suspicious lifecycle hooks, and typosquat candidates.
3. **Severity Threshold (`--fail-on HIGH`)**:
   - `CRITICAL` and `HIGH` findings exit with code `1`, blocking the merge or deploy.
   - `MEDIUM` findings print warnings in the Markdown summary without blocking urgent fixes.

## Rollout Strategy for Existing Projects

1. Run `python tools/vibe_sec_audit.py . --format markdown > security-baseline.md` locally.
2. Fix all `CRITICAL` findings immediately (rotate any exposed keys first!).
3. Add `ci/vibe-predeploy-security-gate.yml` to `.github/workflows/`.
4. Treat every future AI-generated PR as untrusted until the security gate passes green.
