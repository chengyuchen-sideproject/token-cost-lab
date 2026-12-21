#!/usr/bin/env python3
"""
mcp_policy_auditor.py — Zero-dependency CI/CD Gate for MCP Token Budgets & Inline Proxy Compliance.

Checks:
1. Total MCP tool schema token count against --max-tokens (default: 4000).
2. Whether every configured MCP server in .mcp.json / claude_desktop_config.json is wrapped
   by mcp_inline_proxy.py (or an approved proxy binary).
3. Whether policy.json enforces secret redaction and blocks sensitive paths (.env, .ssh, etc.).

Exits non-zero if any CRITICAL finding is detected (ideal for GitHub Actions PR gates).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 3.6))


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit MCP config, schema token bloat, and proxy policy.")
    parser.add_argument("--mcp-config", required=True, help="Path to .mcp.json or claude_desktop_config.json")
    parser.add_argument("--tools-json", required=True, help="Path to exported MCP tools/list JSON")
    parser.add_argument("--policy", required=True, help="Path to proxy_policy.json")
    parser.add_argument("--max-tokens", type=int, default=4000, help="Max allowed MCP schema tokens per turn")
    args = parser.parse_args()

    findings: list[tuple[str, str]] = []

    cfg = json.loads(Path(args.mcp_config).read_text(encoding="utf-8"))
    servers = cfg.get("mcpServers", {})
    for name, spec in servers.items():
        cmd = str(spec.get("command", ""))
        cmd_args = " ".join(str(a) for a in spec.get("args", []))
        full_cmd = f"{cmd} {cmd_args}"
        if "mcp_inline_proxy" not in full_cmd and "proxy" not in cmd.lower():
            findings.append(
                ("CRITICAL", f"MCP server '{name}' runs directly without an inline policy proxy ({cmd}).")
            )
        env = spec.get("env", {})
        for k, v in env.items():
            if isinstance(v, str) and (v.startswith("sk-") or v.startswith("ghp_") or v.startswith("xoxb-")):
                findings.append(
                    ("CRITICAL", f"MCP server '{name}' has hardcoded plaintext secret in env '{k}'.")
                )

    tools_data = json.loads(Path(args.tools_json).read_text(encoding="utf-8"))
    tools = tools_data.get("tools", tools_data) if isinstance(tools_data, dict) else tools_data
    schema_tokens = estimate_tokens(json.dumps(tools, ensure_ascii=False))
    if schema_tokens > args.max_tokens:
        findings.append(
            (
                "WARNING",
                f"MCP tool schemas consume ~{schema_tokens:,} tokens/turn (budget: {args.max_tokens:,}). "
                "Convert low-frequency tools to SKILL.md + CLI wrapper.",
            )
        )

    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    if not policy.get("redact_response_secrets", False):
        findings.append(("CRITICAL", "Policy has redact_response_secrets=false; tool responses can leak keys."))
    if not policy.get("argument_block_rules"):
        findings.append(("WARNING", "Policy has no argument_block_rules to block .env/.ssh exfiltration."))

    print("=== MCP Security & Token Budget Audit ===")
    print(f"Configured MCP servers : {len(servers)}")
    print(f"Exported MCP tools     : {len(tools)} (~{schema_tokens:,} tokens/turn)")
    print(f"Token budget limit     : {args.max_tokens:,} tokens/turn")

    if not findings:
        print("STATUS: PASS (0 findings)")
        return 0

    crit_count = sum(1 for sev, _ in findings if sev == "CRITICAL")
    for sev, msg in findings:
        print(f"  [{sev}] {msg}")
    print(f"\nSTATUS: {'FAIL' if crit_count else 'WARN'} ({crit_count} critical, {len(findings) - crit_count} warnings)")
    return 1 if crit_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
