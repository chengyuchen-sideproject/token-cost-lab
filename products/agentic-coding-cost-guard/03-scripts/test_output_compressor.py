#!/usr/bin/env python3
"""
test_output_compressor.py — Zero-dependency Test Output Compressor for AI Coding Agents
Runs a test command (pytest, jest, vitest, npm test, cargo test, go test) and strips passing
chatter + ANSI codes + verbose banners so your coding agent only sees the exact failures.

Usage:
    python test_output_compressor.py -- pytest
    python test_output_compressor.py -- npm test
    python test_output_compressor.py --max-lines 80 -- cargo test
"""

import argparse
import re
import subprocess
import sys

ANSI_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

NOISE_PATTERNS = (
    re.compile(r"^\s*(PASS|✓|✔|ok\s+\S+)\b"),
    re.compile(r"^\s*passed\b", re.IGNORECASE),
    re.compile(r"^\s*collecting\s+\.\.\.", re.IGNORECASE),
    re.compile(r"^\s*platform\s+.*python", re.IGNORECASE),
    re.compile(r"^\s*cachedir:", re.IGNORECASE),
    re.compile(r"^\s*rootdir:", re.IGNORECASE),
    re.compile(r"^\s*plugins:", re.IGNORECASE),
    re.compile(r"^\s*at\s+.*node_modules", re.IGNORECASE),
)

IMPORTANT_PATTERNS = (
    re.compile(r"(FAIL|FAILED|ERROR|AssertionError|TypeError|ReferenceError|SyntaxError|Traceback|Expected:|Received:|assert\s+)", re.IGNORECASE),
    re.compile(r"^\s*E\s+"),
    re.compile(r"^\s*\d+\s+(failed|passed|error)", re.IGNORECASE),
    re.compile(r"^=+.*(FAIL|ERROR|short test summary|passed|failed).*=$", re.IGNORECASE),
)


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def compress_output(raw: str, max_lines: int = 90) -> tuple[str, int, int]:
    cleaned = strip_ansi(raw)
    lines = cleaned.splitlines()
    raw_tokens = max(1, len(cleaned) // 4)

    kept = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if any(p.search(line) for p in IMPORTANT_PATTERNS):
            kept.append(line)
            continue
        if any(p.search(line) for p in NOISE_PATTERNS):
            continue
        # Keep concise non-noise lines
        kept.append(line)

    if len(kept) > max_lines:
        head = kept[: max_lines // 2]
        tail = kept[-(max_lines - len(head)) :]
        omitted = len(kept) - len(head) - len(tail)
        kept = head + [f"... [{omitted} repetitive lines compressed by Cost Guard] ..."] + tail

    out = "\n".join(kept)
    compressed_tokens = max(1, len(out) // 4)
    return out, raw_tokens, compressed_tokens


def main():
    parser = argparse.ArgumentParser(description="Compress verbose test output for AI coding agents.")
    parser.add_argument("--max-lines", type=int, default=90, help="Max output lines to emit on failure (default: 90)")
    parser.add_argument("cmd", nargs=argparse.REMAINDER, help="Test command to run after --")
    args = parser.parse_args()

    cmd = args.cmd
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print("Usage: python test_output_compressor.py -- <test command>")
        raise SystemExit(2)

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    raw = proc.stdout or ""

    if proc.returncode == 0:
        summary_lines = [l.strip() for l in strip_ansi(raw).splitlines() if l.strip()][-3:]
        raw_tokens = max(1, len(raw) // 4)
        compact = " | ".join(summary_lines) if summary_lines else "All tests passed."
        print(f"[PASS] exit=0 | {compact}")
        print(f"[Cost Guard] Compressed ~{raw_tokens:,} tokens -> ~{max(1, len(compact)//4)} tokens")
        raise SystemExit(0)

    out, raw_tokens, comp_tokens = compress_output(raw, max_lines=args.max_lines)
    saved_pct = max(0, int((1 - comp_tokens / max(1, raw_tokens)) * 100))
    print(f"[FAIL] exit={proc.returncode} | Cost Guard compressed ~{raw_tokens:,} -> ~{comp_tokens:,} tokens ({saved_pct}% saved)\n")
    print(out)
    raise SystemExit(proc.returncode)


if __name__ == "__main__":
    main()
