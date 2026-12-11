#!/usr/bin/env python3
"""
cache_lint.py — Zero-dependency LLM Prompt Cache-Killer Static Auditor.

Scans Python, JavaScript, TypeScript, and JSON/prompt files for the 8 most common
anti-patterns that silently break Anthropic / OpenAI / Gemini prefix prompt caching
(costing 50%–90% of expected input token savings).

Usage:
    python tools/cache_lint.py <path> [--json] [--strict]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

SCAN_EXTENSIONS = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".json", ".txt", ".md"}
IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}

PROMPT_CONTEXT_HINTS = re.compile(
    r"(system_prompt|system\b|messages|prompt|instructions|cache_control|ephemeral|tools|tool_choice|anthropic|openai|gemini|claude)",
    re.IGNORECASE,
)


@dataclass
class Finding:
    rule_id: str
    severity: str  # HIGH, MEDIUM, LOW
    file: str
    line: int
    snippet: str
    reason: str
    fix: str


RULES = [
    {
        "id": "CACHE-001",
        "severity": "HIGH",
        "pattern": re.compile(
            r"(datetime\.now\(|datetime\.utcnow\(|date\.today\(|time\.time\(|Date\.now\(|new Date\(|toISOString\()"
        ),
        "needs_prompt_context": True,
        "reason": "Dynamic timestamp inside a prompt/system-message builder changes the prefix every request, invalidating 100% of prefix cache hits.",
        "fix": "Move timestamps out of the static system prompt into the final user message or round to the current day/hour only in the dynamic suffix.",
    },
    {
        "id": "CACHE-002",
        "severity": "HIGH",
        "pattern": re.compile(r"(uuid\.uuid4\(|uuid4\(|crypto\.randomUUID\(|Math\.random\(|random\.randint\(|nanoid\()"),
        "needs_prompt_context": True,
        "reason": "Random UUID or nonce interpolated near prompt construction busts prefix caching on every call.",
        "fix": "Pass request_id / trace_id via API headers or metadata instead of injecting it into the cached system prompt.",
    },
    {
        "id": "CACHE-003",
        "severity": "HIGH",
        "pattern": re.compile(r"json\.dumps\((?!.*sort_keys\s*=\s*True)"),
        "needs_prompt_context": True,
        "reason": "json.dumps() without sort_keys=True can emit non-deterministic key order for tool schemas or few-shot payloads, silently busting prefix cache.",
        "fix": "Use json.dumps(obj, sort_keys=True, separators=(',', ':')) when serializing schemas or examples into prompts.",
    },
    {
        "id": "CACHE-004",
        "severity": "MEDIUM",
        "pattern": re.compile(r"[\"']role[\"']\s*:\s*[\"']system[\"'].*(\{user_id|\{session|\{request_id|\{today|\{now|\$\{user|\$\{session|\$\{now)"),
        "needs_prompt_context": False,
        "reason": "Per-user or per-session variable interpolated directly into the system role message prevents cross-user / cross-turn cache reuse.",
        "fix": "Keep the system message 100% static and append user/session context in a separate trailing user block after the cache breakpoint.",
    },
    {
        "id": "CACHE-005",
        "severity": "MEDIUM",
        "pattern": re.compile(r"(f[\"']{1,3}|`)\s*[\s\S]{0,120}(rag_context|retrieved_docs|search_results|user_profile)[\s\S]{0,160}(You are|Your role|Instructions|Rules)"),
        "needs_prompt_context": False,
        "reason": "Dynamic RAG/retrieved context appears BEFORE static instructions. Prefix caches match from byte 0, so nothing after dynamic text can be cached.",
        "fix": "Reorder prompt blocks: [1. Static System Instructions + Tool Schemas] -> [Cache Breakpoint] -> [2. Dynamic RAG / User Input].",
    },
    {
        "id": "CACHE-006",
        "severity": "MEDIUM",
        "pattern": re.compile(r"(?<!sorted\()(?<!sorted\(list\()(?:list\(set\(|set\().*(tools|schemas|examples|rules)"),
        "needs_prompt_context": True,
        "reason": "Iterating over a Python set() to build tool definitions or prompt rules produces arbitrary ordering across processes.",
        "fix": "Wrap with sorted(...) before serializing into the prompt or tools array.",
    },
    {
        "id": "CACHE-007",
        "severity": "LOW",
        "pattern": re.compile(r"cache_control.*ephemeral"),
        "needs_prompt_context": False,
        "custom_check": "check_short_block",
        "reason": "Anthropic prompt caching requires >=1,024 tokens (2,048–4,096 for Opus/Haiku) before a cache_control breakpoint to take effect.",
        "fix": "Verify the prefix before this cache_control marker exceeds the model's minimum cacheable token threshold.",
    },
    {
        "id": "CACHE-008",
        "severity": "HIGH",
        "pattern": re.compile(r"while\s+True\s*:|for\s+_\s+in\s+range\(\s*(5[0-9]|[6-9][0-9]|[1-9][0-9]{2,})\s*\)"),
        "needs_prompt_context": True,
        "reason": "Unbounded or high-iteration loop around an LLM call can cause 10x–30x token runaway bills if an agent gets stuck retrying.",
        "fix": "Wrap the agent loop with AgentBudgetGuard (max_turns, max_usd, repeat-tool detection) from sdk/loop_circuit_breaker.py.",
    },
]


def is_prompt_related_file(content: str) -> bool:
    return bool(PROMPT_CONTEXT_HINTS.search(content))


def scan_file(path: Path) -> List[Finding]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    has_prompt_context = is_prompt_related_file(text)
    lines = text.splitlines()
    findings: List[Finding] = []

    for rule in RULES:
        if rule.get("needs_prompt_context") and not has_prompt_context:
            continue
        if rule.get("custom_check") == "check_short_block":
            # Only flag if file is very short (< 2500 chars) and uses ephemeral cache_control
            if len(text) < 2500:
                for idx, line in enumerate(lines, start=1):
                    if rule["pattern"].search(line):
                        findings.append(
                            Finding(
                                rule_id=rule["id"],
                                severity=rule["severity"],
                                file=str(path),
                                line=idx,
                                snippet=line.strip()[:120],
                                reason=rule["reason"],
                                fix=rule["fix"],
                            )
                        )
            continue

        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith(("#", "//", "/*", "*")):
                continue
            if rule["pattern"].search(line):
                findings.append(
                    Finding(
                        rule_id=rule["id"],
                        severity=rule["severity"],
                        file=str(path),
                        line=idx,
                        snippet=stripped[:120],
                        reason=rule["reason"],
                        fix=rule["fix"],
                    )
                )

    return findings


def collect_files(target: Path) -> List[Path]:
    if target.is_file():
        return [target]
    files: List[Path] = []
    for root, dirs, filenames in os.walk(target):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for fname in filenames:
            p = Path(root) / fname
            if p.suffix.lower() in SCAN_EXTENSIONS:
                files.append(p)
    return sorted(files)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit codebases for LLM prompt-cache killers and unbounded agent loops."
    )
    parser.add_argument("path", help="File or directory to scan")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero on MEDIUM as well as HIGH findings",
    )
    args = parser.parse_args()

    target = Path(args.path)
    if not target.exists():
        print(f"Error: path not found: {target}", file=sys.stderr)
        return 2

    files = collect_files(target)
    all_findings: List[Finding] = []
    for f in files:
        all_findings.extend(scan_file(f))

    high_count = sum(1 for x in all_findings if x.severity == "HIGH")
    med_count = sum(1 for x in all_findings if x.severity == "MEDIUM")
    low_count = sum(1 for x in all_findings if x.severity == "LOW")

    if args.json:
        payload = {
            "scanned_files": len(files),
            "summary": {"HIGH": high_count, "MEDIUM": med_count, "LOW": low_count},
            "findings": [asdict(f) for f in all_findings],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(f"=== Prompt Cache & Loop Guard Audit ===")
        print(f"Scanned {len(files)} file(s) | HIGH: {high_count} | MEDIUM: {med_count} | LOW: {low_count}\n")
        if not all_findings:
            print("PASS: No prompt-cache killers or unbounded agent loops detected.")
        else:
            for f in all_findings:
                print(f"[{f.severity}] {f.rule_id}  {f.file}:{f.line}")
                print(f"  Code:   {f.snippet}")
                print(f"  Why:    {f.reason}")
                print(f"  Fix:    {f.fix}\n")

    if high_count > 0 or (args.strict and med_count > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
