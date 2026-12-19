#!/usr/bin/env python3
"""
Jan 2027 LLM Sunset, Price-Cliff & Plaintext Trace-Secret Scanner (Zero Dependencies)
Part of the Jan 2027 LLM Sunset & Price-Cliff Migration Kit (tokens.sysadminplaybook.com)

Usage:
  python tools/sunset_repo_scanner.py <target_dir> [--monthly-tokens-m 50] [--json] [--fail-on-critical] [--fail-on-secret]
"""

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

SCAN_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs",
    ".json", ".jsonl", ".yaml", ".yml", ".toml", ".ini",
    ".env", ".example", ".sh", ".ps1", ".md", ".txt", ".go", ".rb", ".rs", ".java", ".cs", ".php"
}

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".mypy_cache", ".pytest_cache"
}

# Rules: (rule_id, severity, deadline, pattern, description, replacement, cost_multiplier_jan2027)
MODEL_RULES = [
    (
        "OPENAI_EOL_GPT4O_MINI",
        "CRITICAL",
        "2027-01-14",
        re.compile(r"\bgpt-4o-mini(?:-\d{4}-\d{2}-\d{2})?\b"),
        "OpenAI permanently retires gpt-4o-mini on Jan 14, 2027 (hard 404/410 outage).",
        "gpt-6-luna (or claude-haiku-5-5 / deepseek-v4-1-flash)",
        1.0,
    ),
    (
        "OPENAI_EOL_GPT4O",
        "CRITICAL",
        "2027-01-14",
        re.compile(r"\bgpt-4o(?!-mini)(?:-audio-preview|-realtime-preview|-\d{4}-\d{2}-\d{2})?\b"),
        "OpenAI permanently retires gpt-4o endpoints on Jan 14, 2027 (hard outage).",
        "gpt-6-2-sol (or claude-sonnet-5-5 / gemini-3-1-pro)",
        1.0,
    ),
    (
        "OPENAI_EOL_GPT41",
        "CRITICAL",
        "2027-01-14",
        re.compile(r"\bgpt-4\.1(?:-mini|-nano)?(?:-\d{4}-\d{2}-\d{2})?\b"),
        "OpenAI permanently retires gpt-4.1 / 4.1-mini on Jan 14, 2027 (hard outage).",
        "gpt-6-2-sol / gpt-6-luna (verify structured output schema)",
        1.0,
    ),
    (
        "OPENAI_EOL_TTS_LEGACY",
        "CRITICAL",
        "2027-01-14",
        re.compile(r"['\"`]tts-1(?:-hd)?['\"`]"),
        "Legacy OpenAI TTS endpoint (tts-1 / tts-1-hd) scheduled for Jan 2027 shutdown.",
        "gpt-audio-mini / newer streaming voice API",
        1.0,
    ),
    (
        "GEMINI_2X_PRICE_CLIFF",
        "HIGH",
        "2027-01-01",
        re.compile(r"\bgemini-3\.[68]-flash(?:-[a-z0-9-]+)?\b"),
        "Gemini 3.8/3.6 Flash promo ends Dec 31, 2026: rates DOUBLE on Jan 1, 2027 ($0.75/$3.75 -> $1.50/$7.50).",
        "gemini-3-5-flash-lite, gpt-6-luna, or 50% Batch / DeepSeek V4 off-peak",
        2.0,
    ),
    (
        "GEMINI_LEGACY_25_PRO",
        "HIGH",
        "2027-01-01",
        re.compile(r"\bgemini-2\.5-pro(?:-[a-z0-9-]+)?\b"),
        "Legacy Gemini 2.5 Pro auto-routes / sunsets into higher-tier Gemini 4 pricing.",
        "gemini-3-1-pro or claude-sonnet-5-5 with explicit version pin",
        1.5,
    ),
    (
        "OPENAI_LEGACY_FINETUNE",
        "MEDIUM",
        "2026-12-15",
        re.compile(r"\bft:gpt-[a-z0-9._:-]+\b"),
        "OpenAI closed self-serve fine-tuning creation on Dec 15, 2026; legacy ft:* models cannot be retrained self-serve.",
        "Few-shot system prompt + 90% Prompt Caching + Batch API",
        1.0,
    ),
    (
        "GEMINI4_SHORT_CACHE_TTL",
        "MEDIUM",
        "2027-01-12",
        re.compile(r"(?:cache_?ttl|ttl_?seconds?)\s*[:=]\s*(?:['\"])?([1-9]\d?|1\d\d|2[0-8]\d)(?:s)?(?:['\"])?\b", re.IGNORECASE),
        "Cache TTL < 300s detected: starting Jan 12, 2027 Gemini 4 charges 1.25x write fee with a 5-min minimum TTL.",
        "Raise TTL >= 300s (or disable caching when prefix reuse < 2 hits per window)",
        1.25,
    ),
]

# PostHog Dec 2026 Breach guard: detect plaintext AI keys in code or LLM trace logs
SECRET_RULES = [
    ("LEAKED_OPENAI_KEY", re.compile(r"\bsk-(?!or-v1-|ant-)(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b")),
    ("LEAKED_ANTHROPIC_KEY", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b")),
    ("LEAKED_GOOGLE_AI_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("LEAKED_GROQ_KEY", re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b")),
    ("LEAKED_OPENROUTER_KEY", re.compile(r"\bsk-or-v1-[A-Za-z0-9]{20,}\b")),
    ("LEAKED_XAI_KEY", re.compile(r"\bxai-[A-Za-z0-9]{20,}\b")),
]


def mask_secret(raw: str) -> str:
    if len(raw) <= 12:
        return raw[:4] + "..."
    return f"{raw[:8]}...{raw[-4:]}"


def days_until(iso_date: str) -> int:
    today = datetime.date.today()
    target = datetime.date.fromisoformat(iso_date)
    return (target - today).days


def should_scan(path: Path) -> bool:
    if path.name.startswith(".env"):
        return True
    return path.suffix.lower() in SCAN_EXTENSIONS


def scan_target(target: Path) -> list[dict]:
    findings: list[dict] = []
    files = [target] if target.is_file() else []
    if target.is_dir():
        for root, dirs, filenames in os.walk(target):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in filenames:
                p = Path(root) / fn
                if should_scan(p):
                    files.append(p)

    for file_path in sorted(files):
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        rel = str(file_path.relative_to(target)) if target.is_dir() else file_path.name
        for lineno, line in enumerate(text.splitlines(), start=1):
            # Model & pricing deadline rules
            for rule_id, severity, deadline, pattern, desc, replacement, mult in MODEL_RULES:
                m = pattern.search(line)
                if m:
                    findings.append({
                        "category": "MODEL_SUNSET_OR_CLIFF",
                        "rule_id": rule_id,
                        "severity": severity,
                        "deadline": deadline,
                        "days_left": days_until(deadline),
                        "file": rel,
                        "line": lineno,
                        "match": m.group(0),
                        "description": desc,
                        "replacement": replacement,
                        "cost_multiplier": mult,
                    })

            # Plaintext AI key scan (code + JSONL traces)
            for sec_id, sec_pat in SECRET_RULES:
                for sm in sec_pat.finditer(line):
                    findings.append({
                        "category": "PLAINTEXT_SECRET_LEAK",
                        "rule_id": sec_id,
                        "severity": "CRITICAL",
                        "deadline": "IMMEDIATE",
                        "days_left": 0,
                        "file": rel,
                        "line": lineno,
                        "match": mask_secret(sm.group(0)),
                        "description": "Plaintext AI provider API key found (PostHog Dec 2026 MCP/trace harvest risk).",
                        "replacement": "Move to env/secret manager and add regex redaction before logging traces.",
                        "cost_multiplier": 1.0,
                    })

    return findings


def estimate_gemini_cliff_impact(monthly_tokens_m: float) -> dict:
    # Assume typical 80% input / 20% output workload on Gemini 3.8 Flash
    in_m = monthly_tokens_m * 0.80
    out_m = monthly_tokens_m * 0.20
    dec_2026_cost = in_m * 0.75 + out_m * 3.75
    jan_2027_cost = in_m * 1.50 + out_m * 7.50
    return {
        "monthly_tokens_m": monthly_tokens_m,
        "dec_2026_usd": round(dec_2026_cost, 2),
        "jan_2027_usd": round(jan_2027_cost, 2),
        "extra_monthly_usd": round(jan_2027_cost - dec_2026_cost, 2),
        "extra_annual_usd": round((jan_2027_cost - dec_2026_cost) * 12, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan repos and JSONL traces for Jan 2027 LLM sunsets, 2x Flash cliffs, and leaked AI keys."
    )
    parser.add_argument("target", help="Directory or file to scan")
    parser.add_argument("--monthly-tokens-m", type=float, default=25.0,
                        help="Estimated monthly tokens (in millions) for Gemini 2x cliff cost delta preview (default: 25)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    parser.add_argument("--fail-on-critical", action="store_true", help="Exit 1 if any CRITICAL model EOL finding exists")
    parser.add_argument("--fail-on-secret", action="store_true", help="Exit 2 if any plaintext AI API key is detected")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Error: target not found: {target}", file=sys.stderr)
        return 2

    findings = scan_target(target)
    model_critical = [f for f in findings if f["category"] == "MODEL_SUNSET_OR_CLIFF" and f["severity"] == "CRITICAL"]
    model_high = [f for f in findings if f["category"] == "MODEL_SUNSET_OR_CLIFF" and f["severity"] == "HIGH"]
    model_med = [f for f in findings if f["category"] == "MODEL_SUNSET_OR_CLIFF" and f["severity"] == "MEDIUM"]
    secrets = [f for f in findings if f["category"] == "PLAINTEXT_SECRET_LEAK"]
    has_gemini_cliff = any(f["rule_id"] == "GEMINI_2X_PRICE_CLIFF" for f in findings)
    cliff_est = estimate_gemini_cliff_impact(args.monthly_tokens_m) if has_gemini_cliff else None

    if args.json:
        print(json.dumps({
            "scanned_target": str(target),
            "scan_date": datetime.date.today().isoformat(),
            "summary": {
                "total_findings": len(findings),
                "critical_model_eol": len(model_critical),
                "high_price_cliff": len(model_high),
                "medium_warnings": len(model_med),
                "plaintext_secrets": len(secrets),
            },
            "gemini_2x_cliff_estimate": cliff_est,
            "findings": findings,
        }, indent=2))
    else:
        print("=" * 72)
        print(" JAN 2027 LLM SUNSET, PRICE-CLIFF & SECRET-TRACE AUDIT REPORT")
        print("=" * 72)
        print(f" Target      : {target}")
        print(f" Scan Date   : {datetime.date.today().isoformat()}")
        print(f" Findings    : {len(findings)} total | {len(model_critical)} CRITICAL EOL | {len(model_high)} HIGH Cliff | {len(model_med)} MEDIUM | {len(secrets)} LEAKED KEYS")
        print("-" * 72)

        if not findings:
            print(" [PASS] No Jan 2027 sunset models, 2x cliff traps, or plaintext AI keys detected.")
        else:
            for idx, f in enumerate(findings, start=1):
                tag = f"[{f['severity']}]"
                dl = f"Deadline: {f['deadline']} ({f['days_left']}d left)" if f["deadline"] != "IMMEDIATE" else "ACTION: IMMEDIATE ROTATION"
                print(f" {idx:02d}. {tag} {f['rule_id']} @ {f['file']}:{f['line']}")
                print(f"     Match       : {f['match']}   |   {dl}")
                print(f"     Risk        : {f['description']}")
                print(f"     Fix / Swap  : {f['replacement']}")
                print()

        if cliff_est:
            print("-" * 72)
            print(f" GEMINI 3.8/3.6 FLASH 2X CLIFF IMPACT (@ {cliff_est['monthly_tokens_m']}M tokens/mo, 80/20 in/out)")
            print(f"   Dec 2026 Promo Bill : ${cliff_est['dec_2026_usd']:,.2f}/mo")
            print(f"   Jan 2027 2x Bill    : ${cliff_est['jan_2027_usd']:,.2f}/mo  (+${cliff_est['extra_monthly_usd']:,.2f}/mo | +${cliff_est['extra_annual_usd']:,.2f}/yr)")
        print("=" * 72)

    if args.fail_on_secret and secrets:
        return 2
    if args.fail_on_critical and model_critical:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
