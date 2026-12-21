# MCP-to-SKILL.md & Inline Policy Proxy Kit (v1.0)

**Cut 70%–90% of Agent Context Window Bloat + Block Prompt-Injection Exfiltration Chains with Zero Dependencies.**

---

## What Is Inside

| Folder / File | What It Does |
|---|---|
| `tools/mcp_to_skill_converter.py` | Converts any bloated MCP `tools/list` JSON schema into a compact progressive-disclosure `SKILL.md` + `bin/skill_cli.sh` wrapper and calculates monthly USD savings. |
| `tools/mcp_inline_proxy.py` | Deterministic stdio JSON-RPC Inline Policy Proxy (`allow` / `block` / `require_approval`) + automatic secret redaction (`sk-...`, `ghp_...`, AWS keys, JWTs) + JSONL audit log. |
| `tools/mcp_policy_auditor.py` | CI/CD gate that audits `.mcp.json` / `claude_desktop_config.json`, schema token budgets, and inline proxy coverage. |
| `practice-lab/` | 24-tool enterprise MCP fixture, hardened `proxy_policy.json`, attack-replay JSONL traffic (`.env` exfil + `DROP TABLE` + leaked `sk-proj-` response), and sample `.mcp.json`. |
| `mini-course/01..04` | 4 practical step-by-step lessons covering MCP bloat economics, `SKILL.md` + CLI migration, inline proxy architecture, and CI/CD enforcement. |
| `ci/mcp-policy-check.yml` | Drop-in GitHub Actions workflow to block unproxied MCP servers and hardcoded keys on every PR. |

---

## 60-Second Quickstart (Python 3.10+, Zero `pip install`)

### 1. Convert a Bloated MCP Server into `SKILL.md` + CLI Wrapper
```bash
python3 tools/mcp_to_skill_converter.py \
  --input practice-lab/bloated_mcp_tools.json \
  --out-dir practice-lab/out_skill \
  --server-name enterprise-dev-mcp \
  --turns-per-day 60
```

### 2. Replay Prompt-Injection & Exfil Traffic Through the Inline Policy Proxy
```bash
python3 tools/mcp_inline_proxy.py \
  --policy practice-lab/proxy_policy.json \
  --replay-jsonl practice-lab/sample_mcp_traffic.jsonl \
  --audit-log practice-lab/proxy_audit.jsonl
```

### 3. Wrap a Live Stdio MCP Server in `.mcp.json` or `claude_desktop_config.json`
```json
{
  "mcpServers": {
    "github-proxied": {
      "command": "python3",
      "args": [
        "/abs/path/to/tools/mcp_inline_proxy.py",
        "--policy", "/abs/path/to/practice-lab/proxy_policy.json",
        "--audit-log", "/tmp/mcp-audit.jsonl",
        "--",
        "npx", "-y", "@modelcontextprotocol/server-github"
      ]
    }
  }
}
```

### 4. Run the CI Policy & Token-Budget Auditor
```bash
python3 tools/mcp_policy_auditor.py \
  --mcp-config practice-lab/sample_mcp_config.json \
  --tools-json practice-lab/bloated_mcp_tools.json \
  --policy practice-lab/proxy_policy.json \
  --max-tokens 1500
```

---

## Free Companion Calculator
Compare 19 late-2026 LLM API prices & cached-read savings anytime at:
**https://tokens.sysadminplaybook.com/**
