#!/usr/bin/env python3
"""
context_audit.py — Zero-dependency Context Engineering & Anti-Rot CLI Auditor.

Audits AI coding agent context files (CLAUDE.md, AGENTS.md, .cursorrules, SPEC.md, etc.)
for token bloat, cache-busting dynamic timestamps, oversized monolithic instructions,
and generates compact SESSION_STATE.md snapshots so you can reset bloated agent threads
without losing architectural context.

Python 3.9+ stdlib only. No pip installs required.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_CONTEXT_FILES = [
    "CLAUDE.md",
    "AGENTS.md",
    "GEMINI.md",
    "SPEC.md",
    "SESSION_STATE.md",
    ".cursorrules",
    ".windsurfrules",
    ".github/copilot-instructions.md",
]

DYNAMIC_TIMESTAMP_PATTERNS = [
    (re.compile(r"\b20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}"), "ISO timestamp (breaks prefix prompt cache)"),
    (re.compile(r"\{\{\s*(now|timestamp|current_time|date)\s*\}\}", re.I), "Dynamic time template variable"),
    (re.compile(r"\bCurrent (time|date)\s*:", re.I), "Hardcoded current time/date header"),
]

CONFLICT_PAIRS = [
    (re.compile(r"\bnever use\s+([a-zA-Z0-9_\-\.]+)", re.I), re.compile(r"\balways use\s+([a-zA-Z0-9_\-\.]+)", re.I)),
]


def estimate_tokens(text: str) -> int:
    """Fast heuristic (~3.8 chars/token for mixed code/English, conservative for CJK)."""
    if not text:
        return 0
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff\u3040-\u30ff]", text))
    other_chars = max(0, len(text) - cjk_chars)
    return int(round(cjk_chars * 1.5 + other_chars / 3.8))


def discover_context_files(root: Path, extra_paths: List[str]) -> List[Path]:
    found: List[Path] = []
    seen = set()

    candidates = list(DEFAULT_CONTEXT_FILES) + list(extra_paths)
    for rel in candidates:
        p = (root / rel).resolve()
        if p.is_file() and str(p) not in seen:
            found.append(p)
            seen.add(str(p))

    cursor_rules_dir = root / ".cursor" / "rules"
    if cursor_rules_dir.is_dir():
        for p in sorted(cursor_rules_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in {".md", ".mdc", ".txt"} and str(p.resolve()) not in seen:
                found.append(p.resolve())
                seen.add(str(p.resolve()))

    return found


def analyze_file(path: Path, root: Path, max_file_tokens: int) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    tokens = estimate_tokens(text)
    rel_path = os.path.relpath(path, root).replace("\\", "/")

    warnings: List[str] = []
    if tokens > max_file_tokens:
        warnings.append(
            f"Oversized context file ({tokens} tokens > {max_file_tokens} limit): "
            "high risk of lost-in-the-middle attention dilution. Split into progressive-disclosure docs."
        )

    for pattern, reason in DYNAMIC_TIMESTAMP_PATTERNS:
        if pattern.search(text):
            warnings.append(f"Cache-buster detected: {reason}")

    code_blocks = text.count("```") // 2
    if code_blocks > 8:
        warnings.append(
            f"Heavy inline code examples ({code_blocks} fenced blocks): "
            "prefer file-path pointers over pasting full code into always-loaded rules."
        )

    duplicate_lines = 0
    seen_rules = set()
    for line in lines:
        stripped = line.strip()
        if len(stripped) >= 35 and stripped.startswith(("-", "*", "1.", "2.", "3.")):
            norm = re.sub(r"\s+", " ", stripped.lower())
            if norm in seen_rules:
                duplicate_lines += 1
            else:
                seen_rules.add(norm)
    if duplicate_lines > 0:
        warnings.append(f"{duplicate_lines} duplicate bullet rule(s) detected.")

    never_targets = {m.group(1).lower() for m in CONFLICT_PAIRS[0][0].finditer(text)}
    always_targets = {m.group(1).lower() for m in CONFLICT_PAIRS[0][1].finditer(text)}
    conflicts = sorted(never_targets & always_targets)
    if conflicts:
        warnings.append(f"Conflicting never/always rules for: {', '.join(conflicts)}")

    status = "WARN" if warnings else "OK"
    return {
        "file": rel_path,
        "lines": len(lines),
        "bytes": len(text.encode("utf-8")),
        "est_tokens": tokens,
        "status": status,
        "warnings": warnings,
    }


def run_audit(root: Path, max_total_tokens: int, max_file_tokens: int, extra_paths: List[str]) -> Dict[str, Any]:
    files = discover_context_files(root, extra_paths)
    results = [analyze_file(f, root, max_file_tokens) for f in files]
    total_tokens = sum(r["est_tokens"] for r in results)
    warning_count = sum(len(r["warnings"]) for r in results)

    verdict = "PASS"
    reasons: List[str] = []
    if total_tokens > max_total_tokens:
        verdict = "BLOCK"
        reasons.append(f"Total always-loaded context ({total_tokens} tokens) exceeds budget ({max_total_tokens}).")
    elif warning_count > 0:
        verdict = "WARN"
        reasons.append(f"Found {warning_count} context hygiene warning(s).")

    return {
        "root": str(root),
        "verdict": verdict,
        "total_files": len(results),
        "total_est_tokens": total_tokens,
        "max_total_tokens": max_total_tokens,
        "max_file_tokens": max_file_tokens,
        "warning_count": warning_count,
        "reasons": reasons,
        "files": results,
    }


def format_markdown(report: Dict[str, Any]) -> str:
    lines = [
        f"## Context Engineering Audit — `{report['verdict']}`",
        "",
        f"- **Always-loaded files:** {report['total_files']}",
        f"- **Estimated total tokens:** `{report['total_est_tokens']}` / `{report['max_total_tokens']}` budget",
        f"- **Hygiene warnings:** {report['warning_count']}",
        "",
        "| File | Lines | Est. Tokens | Status | Notes |",
        "| --- | ---: | ---: | :---: | --- |",
    ]
    for f in report["files"]:
        notes = "; ".join(f["warnings"]) if f["warnings"] else "Clean"
        lines.append(f"| `{f['file']}` | {f['lines']} | {f['est_tokens']} | **{f['status']}** | {notes} |")
    if not report["files"]:
        lines.append("| *(none found)* | 0 | 0 | WARN | Add a compact `CLAUDE.md` or `AGENTS.md` (<1,500 tokens) |")
    return "\n".join(lines) + "\n"


def get_git_status_files(root: Path) -> List[str]:
    try:
        out = subprocess.check_output(
            ["git", "status", "--short"],
            cwd=str(root),
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return [line.strip() for line in out.splitlines() if line.strip()][:25]
    except Exception:
        return []


def generate_snapshot(root: Path, goal: str, next_step: str, output_path: Path) -> Path:
    changed = get_git_status_files(root)
    changed_block = "\n".join(f"- `{item}`" for item in changed) if changed else "- *(clean working tree)*"
    today = dt.date.today().isoformat()

    content = f"""# SESSION_STATE.md — Compact Handoff Snapshot

> Reset your agent thread now. Start a fresh chat and feed ONLY this file + the target file(s).
> Snapshot date: {today}

## 1. Active Goal (1-2 sentences)
{goal}

## 2. Current Modified Files (from git status)
{changed_block}

## 3. Hard Constraints (Do Not Drift)
- Do not modify files outside the active task scope.
- Do not delete or skip failing tests; fix root causes.
- Keep always-loaded context under 4,000 tokens; read large docs on demand.

## 4. Exact Next Atomic Step
{next_step}

## 5. Verification Command
```bash
# Replace with your exact test / build check before claiming DONE
python -m unittest discover -s . -p "test_*.py"
```
"""
    output_path.write_text(content, encoding="utf-8")
    return output_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Context Engineering & Anti-Rot CLI Auditor (zero-dependency Python 3.9+)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Audit always-loaded agent context files for bloat and rot")
    p_audit.add_argument("--root", default=".", help="Project root directory (default: .)")
    p_audit.add_argument("--max-total-tokens", type=int, default=4500, help="Total token budget (default: 4500)")
    p_audit.add_argument("--max-file-tokens", type=int, default=2000, help="Per-file token limit (default: 2000)")
    p_audit.add_argument("--extra", nargs="*", default=[], help="Additional relative context file paths")
    p_audit.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format")
    p_audit.add_argument("--strict", action="store_true", help="Exit 1 on WARN as well as BLOCK")

    p_snap = sub.add_parser("snapshot", help="Generate a compact SESSION_STATE.md to safely reset a bloated thread")
    p_snap.add_argument("--root", default=".", help="Project root directory (default: .)")
    p_snap.add_argument("--goal", required=True, help="Current task objective in 1-2 sentences")
    p_snap.add_argument("--next-step", required=True, help="Exact next atomic action for the fresh agent session")
    p_snap.add_argument("--out", default="SESSION_STATE.md", help="Output path relative to root")

    return parser


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    if args.command == "audit":
        report = run_audit(root, args.max_total_tokens, args.max_file_tokens, args.extra)
        if args.format == "json":
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(format_markdown(report))

        if report["verdict"] == "BLOCK":
            return 1
        if args.strict and report["verdict"] == "WARN":
            return 1
        return 0

    if args.command == "snapshot":
        out_path = root / args.out
        saved = generate_snapshot(root, args.goal, args.next_step, out_path)
        tokens = estimate_tokens(saved.read_text(encoding="utf-8"))
        print(f"Saved compact handoff snapshot -> {saved} (~{tokens} tokens)")
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
