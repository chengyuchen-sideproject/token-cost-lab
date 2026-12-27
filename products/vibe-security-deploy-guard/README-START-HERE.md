# Vibe-Code Pre-Deploy Security & Footgun Guard Kit (v1.0)

> Ship AI-assisted code fast **without** shipping hardcoded keys, open admin routes, slopsquatted packages, or unverified webhooks on Day 1.

## What's Inside

1. **`mini-course/` (3-Lesson Practical Mini-Course)**
   - `01-vibe-coding-silent-footguns.md` — Why AI-generated apps pass functional tests and still get exploited in 24 hours.
   - `02-supply-chain-and-middleware-audit.md` — Catching slopsquatted dependencies, unpinned versions, CORS/auth bypasses, and webhook bugs.
   - `03-pre-deploy-security-gate-ci.md` — Building a $0 automated pre-deploy brake in GitHub Actions.
2. **`tools/` (Zero-Dependency Python 3.9+ CLI Guards)**
   - `vibe_sec_audit.py` — Scans your codebase for 10 high-impact AI coding footguns (hardcoded secrets, CORS `*` with credentials, unverified Stripe/webhook handlers, SQL string interpolation, `eval`/`exec`/`shell=True`, disabled TLS verification, `0.0.0.0` debug servers, open admin routes, permissive `.env` leaks, dangerous `dangerouslySetInnerHTML`). Outputs Markdown & JSON reports and returns non-zero exit code on `CRITICAL`/`HIGH` findings.
   - `dep_slopsquat_guard.py` — Audits `package.json` and `requirements.txt` for unpinned floating versions (`*`, `latest`), risky lifecycle hooks (`postinstall` running `curl`/`bash`), and suspicious typosquat/slopsquat package names.
3. **`ci/vibe-predeploy-security-gate.yml`**
   - Drop-in GitHub Actions workflow that blocks PRs or deploys when critical footguns appear.
4. **`practice-lab/`**
   - Deliberately vulnerable vibe-coded mini app + dependency manifests + `test_security_guards.py` unit test suite so you can test every rule locally in 30 seconds.

## Quickstart (30 Seconds)

```bash
# 1. Run the code footgun scanner on the practice lab
python tools/vibe_sec_audit.py practice-lab --format markdown

# 2. Run the dependency & slopsquat guard
python tools/dep_slopsquat_guard.py practice-lab

# 3. Run the verification test suite
python -m unittest discover -s practice-lab -p "test_*.py" -v
```

## Integrating Into Your Own Repo

1. Copy `tools/vibe_sec_audit.py` and `tools/dep_slopsquat_guard.py` into your repo's `scripts/` folder.
2. Copy `ci/vibe-predeploy-security-gate.yml` into `.github/workflows/`.
3. Push a PR — any `CRITICAL` or `HIGH` finding fails the check before production deploy.

---
Built by **TokenCostLab / SysAdminPlaybook** (`https://tokens.sysadminplaybook.com`)
