# Lesson 2: Supply-Chain Slopsquatting & Middleware Audit

## What Is Slopsquatting?

LLMs occasionally hallucinate plausible-sounding package names that do not exist—like `react-auth-helper-utils` or `fastapi-jwt-guard-pro`. Attackers monitor common LLM hallucinations, register those exact names on npm or PyPI, and embed credential-stealing `postinstall` scripts inside them.

When an agent runs `npm install` or adds a line to `requirements.txt`, you silently pull attacker code into your build environment.

## 3-Step Dependency Hygiene Checklist

1. **Pin exact or bounded versions:** Reject `*`, `latest`, or bare unversioned entries in production manifests.
2. **Inspect lifecycle scripts:** Flag any `preinstall` or `postinstall` script in `package.json` that invokes `curl`, `wget`, `bash`, `sh -c`, `powershell`, or base64 decoding.
3. **Verify newly added packages in PRs:** Before merging any AI-generated PR that edits `package.json`, `package-lock.json`, or `requirements.txt`, check package age, weekly downloads, and exact spelling against typosquats of popular libraries (`express`, `lodash`, `requests`, `fastapi`, `openai`, `stripe`).

## Auditing Auth & Webhook Boundaries

Whenever an agent touches routing or middleware:
- Verify the **order of middleware**: Stripe/GitHub webhook signature checks require the **raw request body**, not a pre-parsed JSON object.
- Ensure every `/admin`, `/billing`, or `/internal` route explicitly declares an auth guard.
- Keep secrets strictly in environment variables and fail closed (crash at startup) if a required secret is missing—never provide a hardcoded fallback string.
