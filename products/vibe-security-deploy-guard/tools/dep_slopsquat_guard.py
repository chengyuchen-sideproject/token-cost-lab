#!/usr/bin/env python3
"""
dep_slopsquat_guard.py — Zero-dependency supply-chain & slopsquatting auditor for package.json and requirements.txt.
Part of the Vibe-Code Pre-Deploy Security & Footgun Guard Kit (TokenCostLab / SysAdminPlaybook).
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List

POPULAR_NPM = {
    "express", "react", "react-dom", "next", "axios", "lodash", "stripe", "zod",
    "tailwindcss", "prisma", "openai", "dotenv", "cors", "jsonwebtoken", "bcrypt",
    "mongoose", "typescript", "vite", "eslint", "chalk", "commander",
}

POPULAR_PYPI = {
    "requests", "fastapi", "flask", "django", "uvicorn", "pydantic", "openai",
    "anthropic", "stripe", "sqlalchemy", "numpy", "pandas", "pytest", "boto3",
    "httpx", "cryptography", "pyjwt", "celery", "redis", "pillow",
}

RISKY_SCRIPT_RE = re.compile(
    r"""(?i)(?:curl\s+|wget\s+|bash\s+-c|sh\s+-c|powershell|base64\s+-d|eval\s*\(|nc\s+-e)"""
)

UNPINNED_NPM_RE = re.compile(r"""^\s*(?:\*|latest|next|canary|>=|>)\s*$""", re.IGNORECASE)

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


@dataclass
class DepFinding:
    rule_id: str
    severity: str
    file: str
    package: str
    issue: str
    remediation: str


def check_typosquat(name: str, known_set: set[str]) -> str | None:
    clean = name.lower().split("/")[-1]
    if clean in known_set:
        return None
    matches = difflib.get_close_matches(clean, known_set, n=1, cutoff=0.82)
    return matches[0] if matches else None


def audit_package_json(path: Path, base: Path) -> List[DepFinding]:
    findings: List[DepFinding] = []
    rel = str(path.relative_to(base)).replace("\\", "/") if path.is_relative_to(base) else str(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return findings

    scripts = data.get("scripts", {}) or {}
    for hook in ("preinstall", "install", "postinstall", "prepare"):
        cmd = scripts.get(hook, "")
        if cmd and RISKY_SCRIPT_RE.search(cmd):
            findings.append(
                DepFinding(
                    rule_id="DEP-001",
                    severity="CRITICAL",
                    file=rel,
                    package=f"scripts.{hook}",
                    issue=f"Suspicious lifecycle script downloads/executes shell payload: {cmd[:80]}",
                    remediation="Inspect and remove remote shell execution from npm lifecycle hooks.",
                )
            )

    for section in ("dependencies", "devDependencies"):
        deps = data.get(section, {}) or {}
        for pkg, ver in deps.items():
            ver_str = str(ver).strip()
            if UNPINNED_NPM_RE.match(ver_str):
                findings.append(
                    DepFinding(
                        rule_id="DEP-002",
                        severity="HIGH",
                        file=rel,
                        package=pkg,
                        issue=f"Unpinned floating version '{ver_str}' in {section}",
                        remediation="Pin an explicit semver version (e.g. '4.19.2' or '^4.19.2') and commit lockfile.",
                    )
                )
            close = check_typosquat(pkg, POPULAR_NPM)
            if close:
                findings.append(
                    DepFinding(
                        rule_id="DEP-003",
                        severity="HIGH",
                        file=rel,
                        package=pkg,
                        issue=f"Possible typosquat/slopsquat of popular npm package '{close}'",
                        remediation=f"Verify '{pkg}' on npmjs.com before installing; did the AI mean '{close}'?",
                    )
                )
    return findings


def audit_requirements_txt(path: Path, base: Path) -> List[DepFinding]:
    findings: List[DepFinding] = []
    rel = str(path.relative_to(base)).replace("\\", "/") if path.is_relative_to(base) else str(path)
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return findings

    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)(.*)$", line)
        if not m:
            continue
        pkg, spec = m.group(1), m.group(2).strip()
        if "==" not in spec:
            findings.append(
                DepFinding(
                    rule_id="DEP-004",
                    severity="MEDIUM",
                    file=rel,
                    package=pkg,
                    issue=f"Unpinned Python dependency '{line}' (missing '==')",
                    remediation="Pin exact production versions (e.g. package==1.2.3) for reproducible builds.",
                )
            )
        close = check_typosquat(pkg, POPULAR_PYPI)
        if close:
            findings.append(
                DepFinding(
                    rule_id="DEP-005",
                    severity="HIGH",
                    file=rel,
                    package=pkg,
                    issue=f"Possible typosquat/slopsquat of popular PyPI package '{close}'",
                    remediation=f"Verify '{pkg}' on pypi.org before installing; did the AI mean '{close}'?",
                )
            )
    return findings


def audit_directory(target: Path) -> List[DepFinding]:
    base = target if target.is_dir() else target.parent
    findings: List[DepFinding] = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            p = Path(dirpath) / fname
            if fname == "package.json":
                findings.extend(audit_package_json(p, base))
            elif fname == "requirements.txt" or fname.endswith("-requirements.txt"):
                findings.extend(audit_requirements_txt(p, base))
    return findings


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit package.json and requirements.txt for supply-chain risks.")
    parser.add_argument("target", nargs="?", default=".", help="Directory to audit")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    findings = audit_directory(target)

    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        if not findings:
            print(f"# Dependency & Slopsquat Audit (`{args.target}`)\n\n✅ **0 supply-chain issues detected.**")
        else:
            print(f"# Dependency & Slopsquat Audit (`{args.target}`)\n")
            print("| Severity | Rule | File | Package | Issue |")
            print("|---|---|---|---|---|")
            for f in findings:
                print(f"| **{f.severity}** | `{f.rule_id}` | `{f.file}` | `{f.package}` | {f.issue} |")

    has_blocking = any(f.severity in ("CRITICAL", "HIGH") for f in findings)
    return 1 if has_blocking else 0


if __name__ == "__main__":
    raise SystemExit(main())
