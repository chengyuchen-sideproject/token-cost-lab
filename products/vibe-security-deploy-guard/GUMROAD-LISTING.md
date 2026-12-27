# Gumroad Listing Copy — Vibe-Code Pre-Deploy Security & Footgun Guard Kit

## Title
Vibe-Code Pre-Deploy Security & Footgun Guard Kit (+ 3-Lesson Course)

## Price
$19 (Launch Promo Code: `LAUNCH50` → **$9.50**)

## URL Slug
`vibe-security-deploy-guard`

## Summary / Description
AI coding agents make shipping an MVP in 48 hours effortless—and make shipping silent security debt just as effortless.

Your functional tests are green. Your UI looks great. And buried in line 142 of an AI-refactored file is `Access-Control-Allow-Origin: *` with credentials enabled, a skipped Stripe webhook signature check, an unpinned npm package, or a fallback hardcoded JWT secret.

This kit gives solo developers and indie hackers a **zero-dependency, $0/month automated pre-deploy brake** you can drop into any repo in 2 minutes.

### What You Get
- **3-Lesson Practical Mini-Course (Markdown):**
  1. *Vibe Coding's Silent Footguns* — The exact 10 vulnerabilities coding agents repeatedly introduce.
  2. *Supply Chain, Slopsquatting & Middleware Bypasses* — Auditing `package.json`, `requirements.txt`, and auth/webhook boundaries.
  3. *Zero-Cost Pre-Deploy CI Gate* — Enforcing automated security brakes before anything hits production.
- **2 Production-Ready Python CLI Tools (Zero External Dependencies):**
  - `vibe_sec_audit.py` — Detects hardcoded secrets, CORS/credential misconfigs, unverified webhooks, raw SQL interpolation, `shell=True`/`eval`, disabled TLS checks, and debug binds. Exports Markdown + JSON reports with CI exit codes.
  - `dep_slopsquat_guard.py` — Flags unpinned versions (`*`, `latest`), suspicious `postinstall` shell commands, and common typosquatting/slopsquatting package patterns.
- **Drop-In GitHub Actions Workflow (`vibe-predeploy-security-gate.yml`):** Blocks merges automatically when `HIGH` or `CRITICAL` issues appear.
- **Hands-On Practice Lab + Unit Tests:** Run both scanners against a deliberately vulnerable vibe-coded app and verify every detection rule locally.

### Requirements
- Python 3.9+ (standard library only — no `pip install`, no SaaS subscription, no telemetry).
