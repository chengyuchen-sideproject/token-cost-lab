# AI Agent Security & MCP Guardrail Kit (v1.0)

**Stop MCP context bloat. Block indirect prompt injection. Lock down `.env` & shell access for Claude Code, Cursor, Windsurf, and Gemini CLI.**

Zero third-party dependencies (`Python 3.8+` stdlib + `Bash`). Everything runs 100% locally on your machine — no cloud telemetry, no SaaS subscriptions.

---

## What's Inside

```text
ai-agent-security-mcp-kit/
├── README.md                                  # Quickstart (you are here)
├── course/
│   └── MINI-COURSE-AI-AGENT-SECURITY-MCP.md   # 4-Module Hands-On Mini Course + Labs
├── tools/
│   ├── mcp_bloat_auditor.py                   # Audit MCP token tax & Excessive Agency risk
│   ├── agent_secret_guard.py                  # Scan secrets + generate .claudeignore / .cursorignore
│   └── prompt_injection_scanner.py            # Detect indirect prompt injection in docs/issues/PRs
├── templates/
│   ├── claude-settings-hardened.json          # Drop-in .claude/settings.json deny-list & audit hook
│   └── run_agent_sandbox.sh                   # Least-privilege Docker/Linux agent sandbox wrapper
└── GUMROAD_LISTING.md                         # Product overview & license details
```

---

## 3-Minute Quickstart

### 1. Audit your MCP server token bloat & agency risk
```bash
# Run built-in demo first to see sample output:
python3 tools/mcp_bloat_auditor.py --demo

# Scan your real Claude Desktop or Cursor MCP config:
python3 tools/mcp_bloat_auditor.py --config ~/.cursor/mcp.json
python3 tools/mcp_bloat_auditor.py --config "$APPDATA/Claude/claude_desktop_config.json"
```

### 2. Lock down secrets & generate `.claudeignore` / `.cursorignore` / `.aiexclude`
```bash
# Audit current repo for exposed secrets & risky files:
python3 tools/agent_secret_guard.py --repo .

# Generate hardened ignore files (won't overwrite unless --force is passed):
python3 tools/agent_secret_guard.py --repo . --write-ignores
```

### 3. Scan untrusted READMEs, PRs, or fetched docs before feeding to an agent
```bash
python3 tools/prompt_injection_scanner.py --path ./external-docs/
```

### 4. Drop in hardened Claude Code / Sandbox templates
- Copy `templates/claude-settings-hardened.json` to `.claude/settings.json` in any repo to block destructive shell commands and `.env` reads.
- Run `bash templates/run_agent_sandbox.sh /path/to/repo` to launch an isolated Docker workspace with zero host secrets mounted.

---

## License

Personal & commercial use across unlimited projects you own or work on. Please do not redistribute or resell this kit as a standalone package.

Built by **TokenCostLab / SysAdminPlaybook** — [https://tokens.sysadminplaybook.com](https://tokens.sysadminplaybook.com)
