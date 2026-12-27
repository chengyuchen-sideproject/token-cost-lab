#!/usr/bin/env python3
"""
vibe_sec_audit.py — Zero-dependency static security & footgun scanner for AI-assisted codebases.
Part of the Vibe-Code Pre-Deploy Security & Footgun Guard Kit (TokenCostLab / SysAdminPlaybook).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Tuple

SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

SCAN_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".go", ".rb", ".php", ".yml", ".yaml"
}

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".nuxt", "coverage"
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    file: str
    line: int
    title: str
    snippet: str
    remediation: str


RULES: List[Tuple[str, str, str, re.Pattern, str]] = [
    (
        "VSEC-001",
        "CRITICAL",
        "Hardcoded API Key or Cloud Secret",
        re.compile(
            r"""(?:sk-(?:proj-|live-|ant-)?[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{20,})"""
        ),
        "Move secrets to environment variables / secret manager and rotate the exposed key immediately.",
    ),
    (
        "VSEC-002",
        "CRITICAL",
        "Hardcoded Secret Fallback in Auth/JWT",
        re.compile(
            r"""(?i)(?:jwt_secret|secret_key|session_secret|signing_secret)\s*=\s*(?:process\.env\.[A-Z0-9_]+\s*\|\|\s*|os\.getenv\([^)]+,\s*)?['"][^'"]{4,}['"]"""
        ),
        "Fail closed if the secret env var is missing instead of falling back to a hardcoded string.",
    ),
    (
        "VSEC-003",
        "HIGH",
        "Permissive Wildcard CORS Policy",
        re.compile(
            r"""(?i)(?:Access-Control-Allow-Origin['"]?\s*[:=]\s*['"]\*['"]|cors\(\s*\{\s*origin\s*:\s*(?:['"]\*['"]|true))"""
        ),
        "Restrict CORS origin to an explicit allowlist of trusted production domains.",
    ),
    (
        "VSEC-004",
        "HIGH",
        "Disabled TLS Certificate Verification",
        re.compile(
            r"""(?i)(?:verify\s*=\s*False|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]0['"])"""
        ),
        "Keep TLS verification enabled to prevent man-in-the-middle attacks.",
    ),
    (
        "VSEC-005",
        "HIGH",
        "Command Injection Sink (shell=True / eval / child_process.exec)",
        re.compile(
            r"""(?:subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True|\beval\s*\(|child_process\.exec\s*\()"""
        ),
        "Pass argument lists with shell=False / execFile, and avoid eval() on dynamic input.",
    ),
    (
        "VSEC-006",
        "HIGH",
        "Potential SQL Injection via String Interpolation",
        re.compile(
            r"""(?i)(?:f['"]\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^'"]*\{|`\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^`]*\$\{)"""
        ),
        "Use parameterized queries / prepared statements instead of string interpolation.",
    ),
    (
        "VSEC-007",
        "HIGH",
        "Unverified Webhook Payload Parsing",
        re.compile(
            r"""(?i)(?:webhook|stripe)[^\n]*req\.body\b(?!.*constructEvent|.*verify)"""
        ),
        "Verify cryptographic webhook signatures against the raw request body before processing.",
    ),
    (
        "VSEC-008",
        "MEDIUM",
        "Debug Server Exposed on 0.0.0.0",
        re.compile(
            r"""(?i)(?:app\.run\([^)]*debug\s*=\s*True|host\s*=\s*['"]0\.0\.0\.0['"][^)]*debug\s*=\s*True)"""
        ),
        "Disable debug mode in production and bind behind a reverse proxy.",
    ),
    (
        "VSEC-009",
        "MEDIUM",
        "Raw HTML Injection Sink (XSS Risk)",
        re.compile(
            r"""(?:dangerouslySetInnerHTML|\.innerHTML\s*=)"""
        ),
        "Sanitize untrusted HTML with DOMPurify or render plain text.",
    ),
    (
        "VSEC-010",
        "HIGH",
        "Potentially Unauthenticated Admin or Internal Route",
        re.compile(
            r"""(?i)(?:app|router)\.(?:get|post|put|delete)\(\s*['"]/(?:api/)?(?:admin|internal|debug)[^'"]*['"]\s*,\s*(?:async\s+)?\("""
        ),
        "Insert an explicit authentication & authorization middleware before the route handler.",
    ),
]


def iter_source_files(root: Path) -> List[Path]:
    if root.is_file():
        return [root]
    files: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            p = Path(dirpath) / fname
            if p.suffix.lower() in SCAN_EXTENSIONS:
                files.append(p)
    return sorted(files)


def scan_file(path: Path, base: Path) -> List[Finding]:
    findings: List[Finding] = []
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return findings

    rel = str(path.relative_to(base)) if path.is_relative_to(base) else str(path)
    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or "vsec-ignore" in stripped:
            continue
        for rule_id, severity, title, pattern, remediation in RULES:
            if pattern.search(line):
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        severity=severity,
                        file=rel.replace("\\", "/"),
                        line=idx,
                        title=title,
                        snippet=stripped[:140],
                        remediation=remediation,
                    )
                )
    return findings


def scan_target(target: Path) -> List[Finding]:
    base = target if target.is_dir() else target.parent
    all_findings: List[Finding] = []
    for f in iter_source_files(target):
        all_findings.extend(scan_file(f, base))
    return all_findings


def format_markdown(findings: List[Finding], target: str) -> str:
    if not findings:
        return f"# Vibe-Code Security Audit Report (`{target}`)\n\n✅ **0 findings detected.** Ready for deploy.\n"

    counts = {lvl: sum(1 for f in findings if f.severity == lvl) for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    lines = [
        f"# Vibe-Code Security Audit Report (`{target}`)",
        "",
        f"**Summary:** {len(findings)} findings — CRITICAL: {counts['CRITICAL']} | HIGH: {counts['HIGH']} | MEDIUM: {counts['MEDIUM']} | LOW: {counts['LOW']}",
        "",
        "| Severity | Rule | Location | Issue | Remediation |",
        "|---|---|---|---|---|",
    ]
    for f in findings:
        lines.append(
            f"| **{f.severity}** | `{f.rule_id}` | `{f.file}:{f.line}` | {f.title} | {f.remediation} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pre-deploy security & footgun scanner for AI-assisted codebases.")
    parser.add_argument("target", nargs="?", default=".", help="File or directory to scan")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format")
    parser.add_argument(
        "--fail-on",
        choices=["LOW", "MEDIUM", "HIGH", "CRITICAL", "NONE"],
        default="HIGH",
        help="Minimum severity that triggers exit code 1 (default: HIGH)",
    )
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Error: target not found: {target}", file=sys.stderr)
        return 2

    findings = scan_target(target)
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        print(format_markdown(findings, args.target))

    if args.fail_on == "NONE":
        return 0
    threshold = SEVERITY_RANK[args.fail_on]
    if any(SEVERITY_RANK[f.severity] >= threshold for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
