#!/usr/bin/env python3
"""
MCP Context Bloat & Excessive Agency Auditor (v1.0)
Zero-dependency Python 3.8+ tool by TokenCostLab / SysAdminPlaybook.

Scans Claude Desktop / Cursor / Windsurf MCP config files (or exported tool-schema JSONs)
to estimate per-turn context token tax, score Excessive Agency risk, and suggest native CLI replacements.

Usage:
  python3 mcp_bloat_auditor.py --demo
  python3 mcp_bloat_auditor.py --config ~/.cursor/mcp.json
  python3 mcp_bloat_auditor.py --config "$APPDATA/Claude/claude_desktop_config.json" --turns 30
"""

import argparse
import json
import math
import pathlib
import sys
from typing import Any, Dict, List, Tuple

# Conservative average tool counts & schema token overhead for popular MCP servers
KNOWN_SERVER_PROFILES: Dict[str, Dict[str, Any]] = {
    "github": {
        "est_tools": 38,
        "tokens_per_tool": 165,
        "risk": "HIGH",
        "reason": "Full repo/PR/issue write & token scope",
        "cli_alt": "Use native `gh` CLI (0 schema tokens until called)",
    },
    "filesystem": {
        "est_tools": 14,
        "tokens_per_tool": 130,
        "risk": "MEDIUM",
        "reason": "Broad filesystem read/write if root path is unconstrained",
        "cli_alt": "Use built-in IDE/agent file tools scoped to workspace",
    },
    "postgres": {
        "est_tools": 8,
        "tokens_per_tool": 140,
        "risk": "HIGH",
        "reason": "Direct SQL execution; ensure read-only DB user",
        "cli_alt": "Use `psql` with a read-only role or scoped query script",
    },
    "sqlite": {
        "est_tools": 6,
        "tokens_per_tool": 130,
        "risk": "MEDIUM",
        "reason": "Direct local DB read/write",
        "cli_alt": "Use `sqlite3 -readonly` via CLI",
    },
    "slack": {
        "est_tools": 18,
        "tokens_per_tool": 150,
        "risk": "HIGH",
        "reason": "Can read private channels & post messages externally",
        "cli_alt": "Use a minimal webhook script for outbound notifications only",
    },
    "jira": {
        "est_tools": 32,
        "tokens_per_tool": 180,
        "risk": "HIGH",
        "reason": "Huge JSON schemas + untrusted ticket text (prompt injection vector)",
        "cli_alt": "Use `jira-cli` or a 20-line REST fetch script",
    },
    "notion": {
        "est_tools": 22,
        "tokens_per_tool": 170,
        "risk": "MEDIUM",
        "reason": "Large block schemas; untrusted shared pages",
        "cli_alt": "Export specific pages to local Markdown instead of live MCP",
    },
    "playwright": {
        "est_tools": 28,
        "tokens_per_tool": 155,
        "risk": "HIGH",
        "reason": "Full browser control + arbitrary web content ingestion",
        "cli_alt": "Keep ONLY for browser-automation tasks; disable by default",
    },
    "chrome-devtools": {
        "est_tools": 26,
        "tokens_per_tool": 160,
        "risk": "HIGH",
        "reason": "Live browser session & cookies access",
        "cli_alt": "Enable only when debugging UI; use lazy-loading if supported",
    },
    "fetch": {
        "est_tools": 3,
        "tokens_per_tool": 120,
        "risk": "MEDIUM",
        "reason": "Fetches untrusted external web content (indirect prompt injection)",
        "cli_alt": "Use `curl` + `prompt_injection_scanner.py`",
    },
    "shell": {
        "est_tools": 4,
        "tokens_per_tool": 130,
        "risk": "CRITICAL",
        "reason": "Arbitrary shell execution without deny-list",
        "cli_alt": "Remove MCP shell; use host agent shell with `.claude/settings.json` deny-list",
    },
    "docker": {
        "est_tools": 20,
        "tokens_per_tool": 155,
        "risk": "CRITICAL",
        "reason": "Container creation can escalate to host root via bind mounts",
        "cli_alt": "Use explicit `docker` CLI commands with human approval",
    },
}

SENSITIVE_ENV_HINTS = ("KEY", "TOKEN", "SECRET", "PASS", "AUTH", "CREDENTIAL", "DATABASE_URL")
HIGH_RISK_WORDS = ("shell", "bash", "exec", "ssh", "root", "admin", "delete", "drop", "stripe", "aws", "prod")

DEMO_CONFIG = {
    "mcpServers": {
        "github": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-github"],
            "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_demo_token_123456"},
        },
        "postgres-prod": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-postgres", "postgres://admin:pass@db.example.com/prod"],
        },
        "jira": {
            "command": "npx",
            "args": ["-y", "mcp-server-jira"],
            "env": {"JIRA_API_TOKEN": "demo_jira_secret"},
        },
        "playwright": {
            "command": "npx",
            "args": ["-y", "@playwright/mcp@latest"],
        },
        "filesystem": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", "/"],
        },
    }
}


def estimate_tokens_from_obj(obj: Any) -> int:
    raw = json.dumps(obj, ensure_ascii=False)
    return max(1, math.ceil(len(raw) / 3.8))


def match_profile(server_name: str, cfg: Dict[str, Any]) -> Tuple[int, int, str, str, str]:
    blob = (server_name + " " + json.dumps(cfg)).lower()
    for key, prof in KNOWN_SERVER_PROFILES.items():
        if key in blob:
            tokens = prof["est_tools"] * prof["tokens_per_tool"]
            return prof["est_tools"], tokens, prof["risk"], prof["reason"], prof["cli_alt"]
    # Fallback heuristic for unknown MCP servers
    risk = "HIGH" if any(w in blob for w in HIGH_RISK_WORDS) else "LOW"
    reason = "Matches high-privilege keyword" if risk == "HIGH" else "Custom MCP server (verify tool count)"
    return 10, 1450, risk, reason, "Verify if a simple CLI script can replace this server"


def audit_config(data: Dict[str, Any], turns: int, price_per_1m_input: float) -> Dict[str, Any]:
    servers = data.get("mcpServers") or data.get("servers") or {}
    if not isinstance(servers, dict):
        # Support raw tool schema list export: {"tools": [...]}
        if isinstance(data.get("tools"), list):
            tool_tokens = sum(estimate_tokens_from_obj(t) for t in data["tools"])
            return {
                "mode": "schema_export",
                "server_count": 1,
                "total_tools": len(data["tools"]),
                "tokens_per_turn": tool_tokens,
                "session_tokens": tool_tokens * turns,
                "est_session_cost_usd": round((tool_tokens * turns / 1_000_000) * price_per_1m_input, 4),
                "findings": [],
            }
        raise ValueError("Unsupported JSON format: expected 'mcpServers', 'servers', or 'tools'.")

    findings: List[Dict[str, Any]] = []
    total_tools = 0
    total_tokens = 0

    for name, cfg in servers.items():
        cfg = cfg if isinstance(cfg, dict) else {}
        est_tools, est_tokens, risk, reason, cli_alt = match_profile(name, cfg)
        warnings: List[str] = []

        # Check hardcoded secrets in env or args
        env_map = cfg.get("env") or {}
        if isinstance(env_map, dict):
            for k, v in env_map.items():
                if any(h in k.upper() for h in SENSITIVE_ENV_HINTS) and isinstance(v, str) and len(v) > 8 and not v.startswith("${"):
                    warnings.append(f"Plaintext secret in config env: `{k}` (use env var indirection or secret manager)")
        args_str = " ".join(str(a) for a in cfg.get("args", []))
        if "://" in args_str and "@" in args_str:
            warnings.append("Credentials embedded directly in CLI args (visible in `ps aux`)")
        if " /" in f" {args_str} " or args_str.strip() == "/":
            warnings.append("Filesystem server appears scoped to root `/` — restrict to project directory!")
            risk = "CRITICAL"
        if "prod" in name.lower() or "prod" in args_str.lower():
            warnings.append("References `prod` environment — never grant autonomous agents prod write access")
            risk = "CRITICAL"

        total_tools += est_tools
        total_tokens += est_tokens
        findings.append({
            "server": name,
            "est_tools": est_tools,
            "est_tokens_per_turn": est_tokens,
            "risk": risk,
            "reason": reason,
            "cli_alternative": cli_alt,
            "warnings": warnings,
        })

    session_tokens = total_tokens * turns
    est_cost = (session_tokens / 1_000_000) * price_per_1m_input
    return {
        "mode": "mcp_config",
        "server_count": len(servers),
        "total_tools": total_tools,
        "tokens_per_turn": total_tokens,
        "turns": turns,
        "session_tokens": session_tokens,
        "est_session_cost_usd": round(est_cost, 4),
        "findings": findings,
    }


def print_report(report: Dict[str, Any]) -> None:
    print("=" * 72)
    print("  MCP CONTEXT BLOAT & EXCESSIVE AGENCY AUDIT REPORT")
    print("=" * 72)
    print(f"  Active MCP Servers : {report['server_count']}")
    print(f"  Estimated Tools    : {report['total_tools']}")
    print(f"  Token Tax / Turn   : ~{report['tokens_per_turn']:,} tokens (before you type 'hi')")
    if "turns" in report:
        print(f"  {report['turns']}-Turn Session Tax : ~{report['session_tokens']:,} input tokens (~${report['est_session_cost_usd']:.4f} uncached)")
    print("-" * 72)

    if report["server_count"] > 3:
        print(f"  [!] BLOAT ALERT: You have {report['server_count']} active MCP servers (recommended: <= 3).")
        print("      Trim thin API wrappers to native CLIs to reclaim context & accuracy.\n")

    for f in report.get("findings", []):
        print(f"  * {f['server']}  [{f['risk']}]  (~{f['est_tools']} tools, ~{f['est_tokens_per_turn']:,} tok/turn)")
        print(f"      Why : {f['reason']}")
        print(f"      Tip : {f['cli_alternative']}")
        for w in f["warnings"]:
            print(f"      [WARN] {w}")
    print("=" * 72)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit MCP config for context bloat & excessive agency.")
    parser.add_argument("--config", type=str, help="Path to MCP config JSON (claude_desktop_config.json / mcp.json)")
    parser.add_argument("--demo", action="store_true", help="Run against built-in demo config")
    parser.add_argument("--turns", type=int, default=30, help="Estimated turns per coding session (default: 30)")
    parser.add_argument("--price", type=float, default=3.0, help="Input price per 1M tokens in USD (default: 3.0)")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    if args.demo:
        data = DEMO_CONFIG
    elif args.config:
        p = pathlib.Path(args.config).expanduser()
        if not p.exists():
            print(f"Error: config file not found: {p}", file=sys.stderr)
            return 1
        data = json.loads(p.read_text(encoding="utf-8"))
    else:
        parser.print_help()
        return 1

    report = audit_config(data, turns=args.turns, price_per_1m_input=args.price)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
