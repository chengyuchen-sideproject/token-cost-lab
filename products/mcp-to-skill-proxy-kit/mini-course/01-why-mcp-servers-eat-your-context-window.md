# Lesson 1: Why MCP Servers Quietly Eat 40% of Your Context Window

## The Hidden Tax of "Connect Everything via MCP"
Model Context Protocol (MCP) became the default integration layer for coding agents in 2026. Plug in GitHub, Jira, Slack, Postgres, Sentry, and Kubernetes MCP servers, and your agent instantly has 60–120 tools.

Here is the billing math most developers miss:
- Every MCP tool injects its full JSON schema (name, verbose description, parameter types, nested descriptions) into **every single turn** of your agent loop.
- A typical 40-tool MCP stack adds **15,000–48,000 input tokens** before you even type `"fix the failing test"`.
- Even with 80% prompt caching, cache writes, mid-session model switches, and 50-turn debugging loops multiply that static tax into **$40–$180/month per developer**—while also degrading tool-selection accuracy ("lost in the middle").

## The 80/20 Rule of Agent Tooling
Not every integration deserves a persistent MCP server:
- **Keep as MCP (behind an Inline Proxy):** High-frequency stateful tools that require structured bidirectional sessions (e.g., local database introspection, live IDE diagnostics).
- **Convert to `SKILL.md` + `curl`/CLI:** Low-frequency REST/CLI workflows (GitHub issues, Jira transitions, Slack notifications, AWS Cost Explorer, Sentry lookups).

## Action Step
Run `tools/mcp_to_skill_converter.py` against `practice-lab/bloated_mcp_tools.json` to measure your baseline schema bloat per turn and monthly USD impact.
