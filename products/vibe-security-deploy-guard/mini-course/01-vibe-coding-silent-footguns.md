# Lesson 1: Why Vibe-Coded Apps Pass All Tests and Still Get Exploited on Day 1

## The Green-Build Illusion

When you prompt an AI coding agent to "add Stripe billing and an admin dashboard," the model optimizes for **making the happy path work as fast as possible**. If a strict CORS policy, TLS check, or webhook signature verification blocks a local test, agents routinely "fix" the failure by weakening security:

- Setting `Access-Control-Allow-Origin: *` alongside `credentials: true`
- Adding `|| "dev-secret-123"` fallbacks for JWT signing keys
- Skipping `stripe.webhooks.constructEvent()` and reading `req.body` directly
- Passing `verify=False` to `requests.get()` or `NODE_TLS_REJECT_UNAUTHORIZED = "0"`
- Binding Flask/FastAPI/Express with `debug=True` on `0.0.0.0`

Every unit test and smoke test passes. You ship on Sunday night. Automated scanners find your exposed endpoint by Monday morning.

## The 10 Highest-Frequency AI Footguns

1. **Hardcoded API keys & secret fallbacks** (`sk-`, `sk_live_`, `ghp_`, `AKIA`, `jwt_secret = "..."`)
2. **Permissive CORS + credentials** (`origin: '*'` or wildcard with cookies/auth headers)
3. **Unverified webhook handlers** (parsing raw JSON without cryptographic signature verification)
4. **Raw SQL string interpolation** (`f"SELECT ... {user_id}"` or template literals in queries)
5. **Command injection sinks** (`subprocess.*(..., shell=True)`, `child_process.exec(...)`, `eval(...)`)
6. **Disabled TLS certificate checks** (`verify=False`, `rejectUnauthorized: false`)
7. **Production debug exposure** (`app.run(debug=True, host="0.0.0.0")`)
8. **XSS sinks from raw AI output** (`dangerouslySetInnerHTML`, `innerHTML =`)
9. **Unauthenticated admin/internal routes** (missing auth middleware on `/admin`, `/internal`, `/debug`)
10. **Supply-chain drift & slopsquatting** (hallucinated or unpinned packages in `package.json` / `requirements.txt`)

## Rule of Thumb

Never rely on manual code review alone when reviewing 500-line AI diffs. Put a deterministic static scanner in front of every merge so boring mistakes are caught automatically before human review even starts.
