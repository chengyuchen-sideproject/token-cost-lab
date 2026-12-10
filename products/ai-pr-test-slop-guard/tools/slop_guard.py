#!/usr/bin/env python3
"""
AI PR & Test Slop Guard (v1.0)
Zero-dependency static auditor for AI-generated unit tests (Python & JS/TS).
Detects tautological assertions, mock-only theater, assertion-free tests,
swallowed exceptions, flaky sleeps, duplicate test bodies, and oversized test dumps.

Usage:
    python slop_guard.py path/to/tests
    python slop_guard.py . --format markdown --strict --max-score 30
    python slop_guard.py . --git-staged --strict
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Tuple


TEST_FILE_PATTERNS = (
    re.compile(r"(^|/|\\)test_.*\.py$", re.I),
    re.compile(r".*_test\.py$", re.I),
    re.compile(r".*\.(test|spec)\.(js|jsx|ts|tsx|mjs|cjs)$", re.I),
)

SEVERITY_WEIGHTS = {
    "CRITICAL": 20,
    "HIGH": 12,
    "MEDIUM": 6,
    "LOW": 3,
}


@dataclass
class Finding:
    file: str
    line: int
    rule: str
    severity: str
    message: str
    snippet: str = ""


def is_test_file(path: Path) -> bool:
    s = str(path).replace("\\", "/")
    return any(p.search(s) for p in TEST_FILE_PATTERNS)


def discover_files(targets: List[str], git_staged: bool = False) -> List[Path]:
    if git_staged:
        try:
            out = subprocess.check_output(
                ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            paths = [Path(line.strip()) for line in out.splitlines() if line.strip()]
            return [p for p in paths if p.exists() and is_test_file(p)]
        except Exception:
            return []

    found: List[Path] = []
    skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
    for t in targets:
        p = Path(t)
        if p.is_file():
            found.append(p)
        elif p.is_dir():
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in skip_dirs]
                for f in files:
                    fp = Path(root) / f
                    if is_test_file(fp):
                        found.append(fp)
    return sorted(set(found))


def audit_python_file(path: Path) -> Tuple[List[Finding], int]:
    findings: List[Finding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    loc = len(lines)

    if loc > 600:
        findings.append(
            Finding(
                file=str(path),
                line=1,
                rule="OVERSIZED_TEST_FILE",
                severity="MEDIUM",
                message=f"Test file has {loc} lines (>600). Likely an unsplit AI test dump.",
            )
        )

    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        findings.append(
            Finding(
                file=str(path),
                line=exc.lineno or 1,
                rule="SYNTAX_ERROR",
                severity="HIGH",
                message=f"Could not parse Python test file: {exc.msg}",
            )
        )
        return findings, loc

    body_hashes: Dict[str, Tuple[str, int]] = {}

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            start = node.lineno
            end = getattr(node, "end_lineno", start)
            func_src = "\n".join(lines[start - 1 : end])

            # 1. Assertion count & tautology check
            assertions = [
                n for n in ast.walk(node)
                if isinstance(n, ast.Assert)
                or (
                    isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute)
                    and n.func.attr.startswith("assert")
                )
            ]
            if len(assertions) == 0:
                findings.append(
                    Finding(
                        file=str(path),
                        line=start,
                        rule="ASSERTION_FREE_TEST",
                        severity="HIGH",
                        message=f"Test '{node.name}' has 0 assertions (smoke-only slop).",
                        snippet=lines[start - 1].strip() if start - 1 < loc else "",
                    )
                )

            for a in assertions:
                if isinstance(a, ast.Assert):
                    test_expr = a.test
                    # assert True / assert 1
                    if isinstance(test_expr, ast.Constant) and bool(test_expr.value) is True:
                        findings.append(
                            Finding(
                                file=str(path),
                                line=a.lineno,
                                rule="TAUTOLOGICAL_ASSERT",
                                severity="CRITICAL",
                                message=f"Tautological assertion in '{node.name}' (always True).",
                                snippet=lines[a.lineno - 1].strip() if a.lineno - 1 < loc else "",
                            )
                        )
                    # assert x == x
                    if (
                        isinstance(test_expr, ast.Compare)
                        and len(test_expr.ops) == 1
                        and isinstance(test_expr.ops[0], ast.Eq)
                        and len(test_expr.comparators) == 1
                        and ast.dump(test_expr.left) == ast.dump(test_expr.comparators[0])
                    ):
                        findings.append(
                            Finding(
                                file=str(path),
                                line=a.lineno,
                                rule="TAUTOLOGICAL_ASSERT",
                                severity="CRITICAL",
                                message=f"Self-comparing assertion (x == x) in '{node.name}'.",
                                snippet=lines[a.lineno - 1].strip() if a.lineno - 1 < loc else "",
                            )
                        )

            # 2. Mock-only theater
            mock_hits = len(re.findall(r"\b(MagicMock|Mock|AsyncMock|patch|monkeypatch\.setattr)\b", func_src))
            if mock_hits >= 4:
                findings.append(
                    Finding(
                        file=str(path),
                        line=start,
                        rule="MOCK_THEATER",
                        severity="HIGH",
                        message=f"Test '{node.name}' uses {mock_hits} mocks/patches. Verify it tests real logic, not mock wiring.",
                        snippet=lines[start - 1].strip() if start - 1 < loc else "",
                    )
                )

            # 3. Swallowed exceptions inside tests
            for sub in ast.walk(node):
                if isinstance(sub, ast.ExceptHandler):
                    if len(sub.body) == 1 and isinstance(sub.body[0], (ast.Pass, ast.Expr)):
                        findings.append(
                            Finding(
                                file=str(path),
                                line=sub.lineno,
                                rule="SWALLOWED_EXCEPTION",
                                severity="CRITICAL",
                                message=f"Swallowed exception (except: pass) in '{node.name}' hides real failures.",
                                snippet=lines[sub.lineno - 1].strip() if sub.lineno - 1 < loc else "",
                            )
                        )

            # 4. Flaky sleep calls
            for sub in ast.walk(node):
                if (
                    isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "sleep"
                ):
                    findings.append(
                        Finding(
                            file=str(path),
                            line=sub.lineno,
                            rule="FLAKY_SLEEP",
                            severity="MEDIUM",
                            message=f"Hardcoded sleep() in '{node.name}' slows CI and causes flaky tests.",
                            snippet=lines[sub.lineno - 1].strip() if sub.lineno - 1 < loc else "",
                        )
                    )

            # 5. Copy-paste duplicate test body
            normalized_body = ast.dump(ast.Module(body=node.body, type_ignores=[]))
            digest = hashlib.sha1(normalized_body.encode("utf-8")).hexdigest()[:12]
            if digest in body_hashes:
                orig_name, orig_line = body_hashes[digest]
                findings.append(
                    Finding(
                        file=str(path),
                        line=start,
                        rule="DUPLICATE_TEST_BODY",
                        severity="MEDIUM",
                        message=f"Test '{node.name}' has identical body to '{orig_name}' (line {orig_line}).",
                    )
                )
            else:
                body_hashes[digest] = (node.name, start)

    return findings, loc


def audit_js_file(path: Path) -> Tuple[List[Finding], int]:
    findings: List[Finding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    loc = len(lines)

    if loc > 600:
        findings.append(
            Finding(
                file=str(path),
                line=1,
                rule="OVERSIZED_TEST_FILE",
                severity="MEDIUM",
                message=f"Test file has {loc} lines (>600). Likely an unsplit AI test dump.",
            )
        )

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if re.search(r"expect\s*\(\s*true\s*\)\s*\.\s*toBe\s*\(\s*true\s*\)", stripped):
            findings.append(
                Finding(
                    file=str(path),
                    line=idx,
                    rule="TAUTOLOGICAL_ASSERT",
                    severity="CRITICAL",
                    message="Tautological assertion: expect(true).toBe(true).",
                    snippet=stripped,
                )
            )
        if re.search(r"expect\s*\(\s*([a-zA-Z0-9_]+)\s*\)\s*\.\s*toBe\s*\(\s*\1\s*\)", stripped):
            findings.append(
                Finding(
                    file=str(path),
                    line=idx,
                    rule="TAUTOLOGICAL_ASSERT",
                    severity="CRITICAL",
                    message="Self-comparing assertion: expect(x).toBe(x).",
                    snippet=stripped,
                )
            )
        if re.search(r"catch\s*(\([^)]*\))?\s*\{\s*(//.*)?\}", stripped):
            findings.append(
                Finding(
                    file=str(path),
                    line=idx,
                    rule="SWALLOWED_EXCEPTION",
                    severity="CRITICAL",
                    message="Empty catch {} block inside test hides real failures.",
                    snippet=stripped,
                )
            )
        if re.search(r"setTimeout\s*\(", stripped):
            findings.append(
                Finding(
                    file=str(path),
                    line=idx,
                    rule="FLAKY_SLEEP",
                    severity="MEDIUM",
                    message="Hardcoded setTimeout() in test causes flakiness and slow CI.",
                    snippet=stripped,
                )
            )

    # Mock theater heuristic per file
    mock_count = len(re.findall(r"\b(jest\.fn|jest\.mock|vi\.fn|vi\.mock|sinon\.stub)\b", text))
    expect_count = len(re.findall(r"\bexpect\s*\(", text))
    if mock_count >= 5 and mock_count >= expect_count:
        findings.append(
            Finding(
                file=str(path),
                line=1,
                rule="MOCK_THEATER",
                severity="HIGH",
                message=f"High mock-to-assertion ratio ({mock_count} mocks vs {expect_count} expects). Likely testing mocks instead of behavior.",
            )
        )

    # Test blocks without expect()
    for match in re.finditer(r"\b(it|test)\s*\(\s*['\"`]([^'\"`]+)['\"`]\s*,\s*(async\s*)?\([^)]*\)\s*=>\s*\{([^}]{0,1200})\}", text, re.S):
        name = match.group(2)
        body = match.group(4)
        if "expect(" not in body and "assert" not in body:
            line_no = text[: match.start()].count("\n") + 1
            findings.append(
                Finding(
                    file=str(path),
                    line=line_no,
                    rule="ASSERTION_FREE_TEST",
                    severity="HIGH",
                    message=f"Test '{name}' contains no expect()/assert calls.",
                )
            )

    return findings, loc


def compute_score(findings: List[Finding]) -> Tuple[int, str]:
    raw = sum(SEVERITY_WEIGHTS.get(f.severity, 5) for f in findings)
    score = min(100, raw)
    if score == 0:
        grade = "A+"
    elif score <= 15:
        grade = "A"
    elif score <= 30:
        grade = "B"
    elif score <= 50:
        grade = "C"
    elif score <= 70:
        grade = "D"
    else:
        grade = "F"
    return score, grade


def format_text(files: List[Path], total_loc: int, findings: List[Finding], score: int, grade: str, max_score: int) -> str:
    out = [
        "============================================================",
        "  AI PR & TEST SLOP GUARD v1.0  (Zero-Token Static Auditor)",
        "============================================================",
        f"Scanned: {len(files)} test file(s) | {total_loc} lines of test code",
        f"Findings: {len(findings)} | Slop Score: {score}/100 (Grade: {grade})",
        "------------------------------------------------------------",
    ]
    if not findings:
        out.append("CLEAN! No AI test slop patterns detected.")
    else:
        for f in findings:
            out.append(f"[{f.severity:<8}] {f.file}:{f.line} ({f.rule})")
            out.append(f"           -> {f.message}")
            if f.snippet:
                out.append(f"              | {f.snippet[:90]}")
    out.append("------------------------------------------------------------")
    status = "PASS" if score <= max_score else f"BLOCKED (score {score} > threshold {max_score})"
    out.append(f"GATE STATUS: {status}")
    return "\n".join(out)


def format_markdown(files: List[Path], total_loc: int, findings: List[Finding], score: int, grade: str, max_score: int) -> str:
    badge = "PASS" if score <= max_score else "BLOCKED"
    lines = [
        f"## AI PR & Test Slop Audit — Grade **{grade}** (`{score}/100`) — `{badge}`",
        "",
        f"Scanned **{len(files)}** test file(s) ({total_loc} LOC). Threshold: `<= {max_score}`.",
        "",
    ]
    if not findings:
        lines.append("No AI test slop patterns detected. Ready for human review.")
    else:
        lines.append("| Severity | File & Line | Rule | Details |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for f in findings:
            lines.append(f"| **{f.severity}** | `{f.file}:{f.line}` | `{f.rule}` | {f.message} |")
    lines.append("")
    lines.append("_Powered by AI PR & Test Slop Guard (0 API tokens burned)._")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Python & JS/TS tests for AI-generated Test Slop.")
    parser.add_argument("targets", nargs="*", default=["."], help="Files or directories to scan")
    parser.add_argument("--git-staged", action="store_true", help="Scan only git staged test files")
    parser.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    parser.add_argument("--max-score", type=int, default=30, help="Maximum allowed Slop Score (default: 30)")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if Slop Score exceeds --max-score")
    args = parser.parse_args()

    files = discover_files(args.targets, git_staged=args.git_staged)
    all_findings: List[Finding] = []
    total_loc = 0

    for fp in files:
        if fp.suffix.lower() == ".py":
            f_list, loc = audit_python_file(fp)
        else:
            f_list, loc = audit_js_file(fp)
        all_findings.extend(f_list)
        total_loc += loc

    score, grade = compute_score(all_findings)

    if args.format == "json":
        payload = {
            "files_scanned": len(files),
            "total_loc": total_loc,
            "slop_score": score,
            "grade": grade,
            "max_score": args.max_score,
            "blocked": score > args.max_score,
            "findings": [asdict(f) for f in all_findings],
        }
        print(json.dumps(payload, indent=2))
    elif args.format == "markdown":
        print(format_markdown(files, total_loc, all_findings, score, grade, args.max_score))
    else:
        print(format_text(files, total_loc, all_findings, score, grade, args.max_score))

    if args.strict and score > args.max_score:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
