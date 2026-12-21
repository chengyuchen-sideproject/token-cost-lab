#!/usr/bin/env python3
"""
mcp_inline_proxy.py — Zero-dependency Deterministic Inline Policy Proxy for MCP (JSON-RPC 2.0).

Sits between an AI coding agent (Claude Code, Cursor, Windsurf, etc.) and an MCP server:
1. Enforces deterministic allow / block / require_approval rules by tool name & argument regex.
2. Redacts leaked secrets (API keys, JWTs, AWS keys, private keys) from tool responses
   BEFORE they enter the LLM context window.
3. Logs every decision to a structured JSONL audit trail.

Supports:
- Live stdio proxy mode:  python mcp_inline_proxy.py --policy policy.json -- <mcp-server-cmd...>
- Replay / CI test mode:  python mcp_inline_proxy.py --policy policy.json --replay-jsonl traffic.jsonl
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_REDACT_PATTERNS = [
    ("OPENAI_KEY", re.compile(r"sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{20,}")),
    ("ANTHROPIC_KEY", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("GITHUB_PAT", re.compile(r"gh[pousr]_[A-Za-z0-9]{24,}")),
    ("AWS_ACCESS_KEY", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("SLACK_TOKEN", re.compile(r"xox[baprs]-[0-9A-Za-z-]{15,}")),
    ("BEARER_JWT", re.compile(r"Bearer\s+[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")),
    ("PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
]


class PolicyEngine:
    def __init__(self, policy: dict[str, Any]) -> None:
        self.default_action = policy.get("default_action", "allow")
        self.blocked_tools = set(policy.get("blocked_tools", []))
        self.approval_tools = set(policy.get("require_approval_tools", []))
        self.allowed_tools = set(policy.get("allowed_tools", []))
        self.arg_block_rules = [
            (r["name"], re.compile(r["pattern"], re.IGNORECASE), r.get("reason", "Blocked argument pattern"))
            for r in policy.get("argument_block_rules", [])
        ]
        self.redact_secrets = bool(policy.get("redact_response_secrets", True))

    def evaluate_call(self, tool_name: str, arguments: Any) -> tuple[str, str]:
        if tool_name in self.blocked_tools:
            return "block", f"Tool '{tool_name}' is explicitly blocked by policy."

        arg_blob = json.dumps(arguments, ensure_ascii=False)
        for rule_name, regex, reason in self.arg_block_rules:
            if regex.search(arg_blob):
                return "block", f"Rule '{rule_name}' triggered: {reason}"

        if tool_name in self.approval_tools:
            return "require_approval", f"Tool '{tool_name}' requires explicit human approval."

        if self.allowed_tools and tool_name not in self.allowed_tools:
            if self.default_action == "block":
                return "block", f"Tool '{tool_name}' not in allowlist (default_action=block)."

        return "allow", "Passed policy checks."

    def redact_obj(self, obj: Any) -> tuple[Any, list[str]]:
        if not self.redact_secrets:
            return obj, []
        hits: list[str] = []

        def _walk(val: Any) -> Any:
            if isinstance(val, str):
                out = val
                for label, pattern in DEFAULT_REDACT_PATTERNS:
                    if pattern.search(out):
                        hits.append(label)
                        out = pattern.sub(f"[REDACTED:{label}]", out)
                return out
            if isinstance(val, list):
                return [_walk(v) for v in val]
            if isinstance(val, dict):
                return {k: _walk(v) for k, v in val.items()}
            return val

        return _walk(obj), sorted(set(hits))


def append_audit(audit_path: Path | None, entry: dict[str, Any]) -> None:
    if not audit_path:
        return
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_replay(engine: PolicyEngine, replay_path: Path, audit_path: Path | None) -> int:
    stats = {"allow": 0, "block": 0, "require_approval": 0, "redacted_responses": 0}
    lines = [ln.strip() for ln in replay_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

    print(f"=== MCP Inline Policy Proxy Replay ({len(lines)} JSON-RPC events) ===")
    for idx, line in enumerate(lines, start=1):
        msg = json.loads(line)
        direction = msg.get("direction", "request")
        payload = msg.get("payload", msg)

        if direction == "request" and payload.get("method") == "tools/call":
            params = payload.get("params", {})
            tool = str(params.get("name", "unknown"))
            args = params.get("arguments", {})
            action, reason = engine.evaluate_call(tool, args)
            stats[action] += 1
            icon = {"allow": "PASS", "block": "BLOCK", "require_approval": "HOLD"}[action]
            print(f"  [{idx:02d}] {icon:<5} tool={tool:<24} | {reason}")
            append_audit(
                audit_path,
                {
                    "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "event": "tools/call",
                    "tool": tool,
                    "action": action,
                    "reason": reason,
                },
            )
        elif direction == "response" or "result" in payload:
            redacted, hits = engine.redact_obj(payload)
            if hits:
                stats["redacted_responses"] += 1
                print(f"  [{idx:02d}] REDACT response secrets stripped: {', '.join(hits)}")
                append_audit(
                    audit_path,
                    {
                        "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                        "event": "response_redact",
                        "secrets_detected": hits,
                    },
                )
            else:
                print(f"  [{idx:02d}] CLEAN response (no secrets detected)")

    print("\nSummary:")
    print(f"  Allowed            : {stats['allow']}")
    print(f"  Blocked            : {stats['block']}")
    print(f"  Approval Required  : {stats['require_approval']}")
    print(f"  Responses Redacted : {stats['redacted_responses']}")
    if audit_path:
        print(f"  Audit log written  : {audit_path}")
    return 0


def run_stdio_proxy(engine: PolicyEngine, cmd: list[str], audit_path: Path | None) -> int:
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        text=True,
        bufsize=1,
    )
    assert proc.stdin and proc.stdout

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            proc.stdin.write(raw_line)
            proc.stdin.flush()
            continue

        if req.get("method") == "tools/call":
            params = req.get("params", {})
            tool = str(params.get("name", "unknown"))
            args = params.get("arguments", {})
            action, reason = engine.evaluate_call(tool, args)
            append_audit(
                audit_path,
                {
                    "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "event": "tools/call",
                    "tool": tool,
                    "action": action,
                    "reason": reason,
                },
            )
            if action in ("block", "require_approval"):
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": req.get("id"),
                    "error": {
                        "code": -32001 if action == "block" else -32002,
                        "message": f"[MCP-INLINE-PROXY:{action.upper()}] {reason}",
                    },
                }
                sys.stdout.write(json.dumps(err_resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
                continue

        proc.stdin.write(line + "\n")
        proc.stdin.flush()
        resp_line = proc.stdout.readline()
        if not resp_line:
            break
        try:
            resp_obj = json.loads(resp_line)
            clean_obj, hits = engine.redact_obj(resp_obj)
            if hits:
                append_audit(
                    audit_path,
                    {
                        "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                        "event": "response_redact",
                        "secrets_detected": hits,
                    },
                )
            sys.stdout.write(json.dumps(clean_obj, ensure_ascii=False) + "\n")
        except json.JSONDecodeError:
            sys.stdout.write(resp_line)
        sys.stdout.flush()

    proc.stdin.close()
    return proc.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic Inline Policy Proxy for MCP.")
    parser.add_argument("--policy", required=True, help="Path to proxy_policy.json")
    parser.add_argument("--audit-log", default="", help="Optional JSONL audit log path")
    parser.add_argument("--replay-jsonl", default="", help="Replay JSON-RPC events from a JSONL file")
    parser.add_argument("server_cmd", nargs=argparse.REMAINDER, help="Downstream MCP server command after --")
    args = parser.parse_args()

    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    engine = PolicyEngine(policy)
    audit_path = Path(args.audit_log) if args.audit_log else None

    if args.replay_jsonl:
        return run_replay(engine, Path(args.replay_jsonl), audit_path)

    cmd = [c for c in args.server_cmd if c != "--"]
    if not cmd:
        raise SystemExit("Provide --replay-jsonl <file> OR downstream MCP command after --.")
    return run_stdio_proxy(engine, cmd, audit_path)


if __name__ == "__main__":
    raise SystemExit(main())
