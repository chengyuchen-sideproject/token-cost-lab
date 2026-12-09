# Gumroad Product Listing — AI Agent Security & MCP Guardrail Kit (v1.0)

- **Product Name:** AI Agent Security & MCP Guardrail Kit (Mini Course + Python/Bash Tools)
- **URL Slug:** `ai-agent-security-mcp-kit`
- **Price:** `$14` (One-time purchase, lifetime updates)
- **File:** `dist/ai-agent-security-mcp-kit-v1.0.zip`
- **Cover:** `dist/cover-ai-agent-security-mcp-kit.jpg`

---

## Short Summary (Gumroad Summary Box)
Stop MCP servers from eating 25,000+ context tokens before you type "hi", block indirect prompt injection, and lock down `.env` & shell access for Claude Code, Cursor, and Gemini CLI. Includes 4-module hands-on mini course + 3 zero-dependency Python security tools + drop-in deny-list & Docker sandbox templates.

---

## Description (Markdown)
Every developer in late 2026 is running AI coding agents with shell access, 6+ MCP servers, and a live `.env` file sitting right in the repo root.

Two things happen quietly:
1. **MCP Context Bloat**: Poorly trimmed MCP servers inject 15,000–35,000 tokens of tool schemas on *every single turn*, burning your quota and making the model dumber.
2. **Excessive Agency & Prompt Injection**: One hidden instruction in a third-party README or GitHub issue can hijack an unconstrained agent into reading `.env`, pushing to `main`, or running destructive shell commands.

**This kit gives you deterministic guardrails in 3 minutes — zero npm/pip bloat, 100% local Python stdlib + Bash.**

### What You Get Inside the ZIP
1. **4-Module Hands-On Mini Course (`MINI-COURSE-AI-AGENT-SECURITY-MCP.md`)**
   - How indirect prompt injection hijacks Claude Code / Cursor / MCP
   - The CLI vs. MCP Decision Matrix (when to delete an MCP server and use a 10-line CLI)
   - Least-privilege sandboxing & `.env` isolation labs
   - Deterministic pre-execution hooks & audit logging
2. **`mcp_bloat_auditor.py` (Python stdlib)**
   - Scans `claude_desktop_config.json`, `.cursor/mcp.json`, or exported MCP tool schemas
   - Estimates exact per-turn token tax, scores **Excessive Agency** risk, and flags servers to replace with native CLIs
3. **`agent_secret_guard.py` (Python stdlib)**
   - Scans your repo for exposed API keys (OpenAI, Anthropic, AWS, Stripe, GitHub, private keys)
   - Auto-generates hardened `.claudeignore`, `.cursorignore`, and `.aiexclude` files
4. **`prompt_injection_scanner.py` (Python stdlib)**
   - Detects zero-width Unicode smuggling, hidden HTML comment overrides, role-hijack phrases, and `curl` exfiltration payloads in untrusted Markdown/docs/issues
5. **Drop-In Hardening Templates**
   - `claude-settings-hardened.json` (deterministic `.claude/settings.json` deny-list for `.env`, `.ssh`, `rm -rf`, `git push --force`)
   - `run_agent_sandbox.sh` (least-privilege Docker sandbox wrapper with zero host secrets mounted)

### Built for Solo Devs & Small Teams
- Zero SaaS lock-in, zero telemetry, 100% readable source code.
- Works on macOS, Linux, and Windows (Python 3.8+).
- Save one leaked key or one blown $200 quota spike and it pays for itself 15x over.
