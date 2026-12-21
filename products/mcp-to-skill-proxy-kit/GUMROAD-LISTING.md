# Gumroad Listing Copy — MCP-to-SKILL.md & Inline Policy Proxy Kit

## Product Name
**MCP-to-SKILL.md & Inline Policy Proxy Kit (Zero-Bloat Agent Tooling + 4-Module Mini-Course)**

## URL Slug
`mcp-to-skill-proxy-kit`

## Price
- **Regular Price:** `$19 USD` (One-time payment)
- **Launch Discount Code:** `LAUNCH50` (50% off -> **`$9.50 USD`**)

## Short Summary (Tagline)
Cut 70%–90% of MCP schema token bloat by converting bloated MCP servers into progressive-disclosure `SKILL.md` + CLI wrappers—and protect the MCP servers you keep with a deterministic zero-dependency Inline Policy Proxy (Allow / Block / Redact).

## Full Description
Every MCP server you plug into Claude Code, Cursor/Grok Build, or Windsurf injects thousands of tokens of JSON schemas into **every single turn**—and hands your coding agent raw read/write access that a single indirect prompt injection in a GitHub Issue can hijack to exfiltrate `.env` secrets.

**Stop paying the MCP context tax—and stop asking your LLM to self-police security.**

This zero-dependency Python toolkit + 4-module hands-on mini-course gives you everything you need to slim down your agent tooling and enforce deterministic tool-call guardrails in under 15 minutes.

### What You Get Inside the ZIP
1. **`tools/mcp_to_skill_converter.py`** — Reads any MCP `tools/list` JSON export, calculates exact per-turn token bloat & monthly USD cost across frontier models, and auto-generates a compact progressive-disclosure `SKILL.md` + `bin/skill_cli.sh` wrapper.
2. **`tools/mcp_inline_proxy.py`** — Zero-dep stdio JSON-RPC Inline Policy Proxy that sits between your coding agent and any MCP server. Enforces deterministic `allow` / `block` / `require_approval` rules on tool names & argument regexes (blocking `.env`, `.ssh`, `DROP TABLE`, `webhook.site`), redacts leaked API keys/JWTs from tool responses before the LLM sees them, and logs every call to JSONL.
3. **`tools/mcp_policy_auditor.py`** — CI/CD audit gate that scans `.mcp.json` / `claude_desktop_config.json` for unproxied MCP servers, hardcoded secrets, and schema token budget overruns.
4. **4-Module Practical Mini-Course (`mini-course/01..04`)** — Step-by-step engineering playbook covering MCP bloat math, `SKILL.md` + CLI migration, inline proxy architecture, and CI enforcement.
5. **Realistic Practice Lab (`practice-lab/`)** — 24-tool enterprise MCP fixture, hardened `proxy_policy.json`, and JSON-RPC attack-replay traffic so you can test every script in 60 seconds.
6. **Drop-In GitHub Actions Workflow (`ci/mcp-policy-check.yml`)** — Prevent unproxied MCP drift on every PR.

### Zero Dependencies. Zero Subscriptions.
- Pure Python 3.10+ standard library (zero `pip install`, works offline).
- Works with Claude Code, Cursor/Grok Build, Windsurf/Devin Desktop, OpenCode, and custom agent harnesses.
- One-time payment, commercial use included.
