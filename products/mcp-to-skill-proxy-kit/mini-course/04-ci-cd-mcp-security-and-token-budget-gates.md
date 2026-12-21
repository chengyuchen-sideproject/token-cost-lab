# Lesson 4: Enforcing MCP Security & Token Budgets in CI/CD

## Prevent Drift Before It Hits `main`
Developer workspaces drift fast. Someone adds a new MCP server on Friday afternoon with a hardcoded `ghp_...` token and 35 unproxied tools—and by Monday your team is burning an extra $300/month with zero guardrails.

## The 3-Check GitHub Actions Gate
Drop `ci/mcp-policy-check.yml` into `.github/workflows/`. On every PR that touches `.mcp.json` or `proxy_policy.json`, `tools/mcp_policy_auditor.py` automatically checks:
1. **Inline Proxy Coverage (CRITICAL):** Every MCP server in `.mcp.json` must invoke `mcp_inline_proxy.py` (or an approved proxy wrapper).
2. **Zero Hardcoded Secrets (CRITICAL):** Fails the build if any `env` block contains raw `sk-`, `ghp_`, or `xoxb-` tokens.
3. **Schema Token Budget (WARNING/FAIL):** Flags any MCP toolset exceeding your per-turn token cap (e.g., 4,000 tokens) so teams convert low-frequency tools to `SKILL.md` + CLI.

Combine this with your monthly FinOps review and you eliminate both runaway context bills and agent exfiltration blind spots in under 15 minutes.
