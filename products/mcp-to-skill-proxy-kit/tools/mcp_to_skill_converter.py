#!/usr/bin/env python3
"""
mcp_to_skill_converter.py — Zero-dependency MCP Schema -> SKILL.md + CLI Wrapper Converter.
Reads an MCP tools/list JSON export, calculates per-turn token & monthly USD bloat,
and generates a compact progressive-disclosure SKILL.md + shell CLI wrapper stubs.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

# Approximate input token $/1M (late-2026 frontier baseline)
MODEL_INPUT_RATES = {
    "Claude Sonnet 4.5 ($3.00/1M)": 3.00,
    "GPT-5.2 ($2.50/1M)": 2.50,
    "Gemini 3.0 Pro ($2.00/1M)": 2.00,
    "Claude Opus 4.5 ($15.00/1M)": 15.00,
}


def estimate_tokens(text: str) -> int:
    # Conservative chars/3.6 heuristic for JSON schemas (heavy punctuation/keys)
    return max(1, math.ceil(len(text) / 3.6))


def sanitize_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "_", name.lower()).strip("_") or "tool"


def group_tools(tools: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for t in tools:
        name = str(t.get("name", "unknown"))
        prefix = name.split("_")[0] if "_" in name else name.split("-")[0]
        groups.setdefault(prefix.lower(), []).append(t)
    return groups


def render_skill_md(tools: list[dict[str, Any]], server_name: str) -> str:
    groups = group_tools(tools)
    lines = [
        "---",
        f"name: {sanitize_slug(server_name)}-cli-skill",
        f"description: Lightweight on-demand CLI recipes replacing the {server_name} MCP server ({len(tools)} tools). Load only when calling {server_name} APIs.",
        "---",
        "",
        f"# {server_name} Lightweight CLI Skill",
        "",
        "Instead of injecting full JSON schemas into every LLM turn, invoke the thin CLI wrapper `./bin/skill_cli.sh <command> [args]` only when needed.",
        "",
        "## Available Commands (Compact Index)",
        "",
    ]
    for grp, items in sorted(groups.items()):
        lines.append(f"### `{grp}` ({len(items)} ops)")
        for t in items:
            name = t.get("name", "unknown")
            desc = str(t.get("description", "")).strip().splitlines()[0][:110]
            props = t.get("inputSchema", {}).get("properties", {})
            req = set(t.get("inputSchema", {}).get("required", []))
            arg_sig = " ".join(
                f"--{k}" + ("*" if k in req else "") for k in list(props.keys())[:5]
            )
            lines.append(f"- `{name}` {arg_sig}: {desc}")
        lines.append("")
    lines.extend(
        [
            "## Safety Rules",
            "- Never pass `.env`, SSH keys, or raw tokens into command arguments.",
            "- Prefer read-only commands first; require explicit user confirmation for write/delete ops.",
            "",
        ]
    )
    return "\n".join(lines)


def render_cli_wrapper(tools: list[dict[str, Any]], server_name: str) -> str:
    lines = [
        "#!/usr/bin/env bash",
        f"# Auto-generated lightweight CLI wrapper replacing {server_name} MCP server",
        "set -euo pipefail",
        "",
        'CMD="${1:-help}"',
        "shift || true",
        "",
        'case "$CMD" in',
    ]
    for t in tools:
        name = sanitize_slug(str(t.get("name", "unknown")))
        desc = str(t.get("description", "")).replace('"', "'").splitlines()[0][:90]
        lines.extend(
            [
                f"  {name})",
                f'    # {desc}',
                f'    echo "[SKILL-CLI] Executing {name} with args: $*"',
                "    # TODO: Replace with direct curl / gh / psql / internal REST call",
                "    ;;",
            ]
        )
    lines.extend(
        [
            "  help|*)",
            f'    echo "Usage: $0 <command> [args] ({len(tools)} commands available)"',
            "    exit 1",
            "    ;;",
            "esac",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert bloated MCP tools/list JSON into compact SKILL.md + CLI stubs and compute token savings."
    )
    parser.add_argument("--input", required=True, help="Path to MCP tools JSON file")
    parser.add_argument("--out-dir", required=True, help="Output directory for SKILL.md & CLI wrapper")
    parser.add_argument("--server-name", default="enterprise-mcp", help="Logical MCP server name")
    parser.add_argument("--turns-per-day", type=int, default=60, help="Average agent turns per day")
    parser.add_argument("--days", type=int, default=22, help="Working days per month")
    args = parser.parse_args()

    raw_text = Path(args.input).read_text(encoding="utf-8")
    data = json.loads(raw_text)
    tools = data.get("tools", data) if isinstance(data, dict) else data
    if not isinstance(tools, list):
        raise SystemExit("Input JSON must be a list of tool objects or {'tools': [...]}.")

    mcp_tokens = estimate_tokens(json.dumps(tools, ensure_ascii=False))
    skill_md = render_skill_md(tools, args.server_name)
    skill_tokens = estimate_tokens(skill_md)
    cli_sh = render_cli_wrapper(tools, args.server_name)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    bin_dir = out_dir / "bin"
    bin_dir.mkdir(exist_ok=True)
    (bin_dir / "skill_cli.sh").write_text(cli_sh, encoding="utf-8")

    # Progressive disclosure: SKILL.md metadata (~90 tokens) loaded always; full SKILL.md loaded on ~15% of turns
    effective_skill_tokens = round(90 + skill_tokens * 0.15)
    saved_per_turn = max(0, mcp_tokens - effective_skill_tokens)
    reduction_pct = (saved_per_turn / mcp_tokens * 100.0) if mcp_tokens else 0.0
    monthly_turns = args.turns_per_day * args.days
    monthly_saved_m = (saved_per_turn * monthly_turns) / 1_000_000.0

    report = {
        "server_name": args.server_name,
        "tool_count": len(tools),
        "mcp_schema_tokens_per_turn": mcp_tokens,
        "skill_md_full_tokens": skill_tokens,
        "skill_md_effective_tokens_per_turn": effective_skill_tokens,
        "tokens_saved_per_turn": saved_per_turn,
        "context_reduction_pct": round(reduction_pct, 1),
        "monthly_turns": monthly_turns,
        "monthly_tokens_saved_millions": round(monthly_saved_m, 3),
        "estimated_monthly_usd_saved": {
            model: round(monthly_saved_m * rate, 2)
            for model, rate in MODEL_INPUT_RATES.items()
        },
    }
    (out_dir / "savings_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"=== MCP -> SKILL.md Conversion Complete ({args.server_name}) ===")
    print(f"Tools converted         : {len(tools)}")
    print(f"Bloated MCP schema      : {mcp_tokens:,} tokens / turn")
    print(f"Compact SKILL.md (full) : {skill_tokens:,} tokens (effective: ~{effective_skill_tokens:,} tokens / turn)")
    print(f"Context bloat reduction : {reduction_pct:.1f}% (-{saved_per_turn:,} tokens / turn)")
    print(f"Monthly tokens saved    : {monthly_saved_m:.2f}M tokens ({monthly_turns} turns/mo)")
    print("Estimated monthly USD saved (uncached input):")
    for model, usd in report["estimated_monthly_usd_saved"].items():
        print(f"  - {model:<30}: ${usd:.2f}/mo")
    print(f"Outputs written to      : {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
