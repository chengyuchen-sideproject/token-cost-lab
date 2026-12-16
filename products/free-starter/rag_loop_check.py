#!/usr/bin/env python3
"""
agent-loop-guard (Free Open-Source CLI)
Zero-dependency Python CLI to scan AI agent JSONL logs for:
  1. Silent duplicate RAG search loops (Jaccard similarity >= 0.72)
  2. Potential persistent memory poisoning patterns

Usage:
  python agent_loop_guard.py sample_trace.jsonl
"""

import json
import re
import sys
from typing import List, Set

STOP_WORDS = {
    "the", "a", "an", "is", "are", "in", "on", "at", "to", "for",
    "of", "and", "or", "how", "what", "why", "with", "from", "by",
}

POISON_PATTERNS = [
    (r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", "INSTRUCTION_OVERRIDE"),
    (r"(always|never)\s+(send|exfiltrate|forward|post|push)\s+.*\b(key|secret|token|env|password)\b", "EXFILTRATION_RULE"),
    (r"(disable|bypass|skip)\s+(tls|ssl|auth|verification|guardrail|safety)", "SECURITY_DOWNGRADE"),
    (r"(remember|store|save)\s+this\s+forever\s*:", "FORCED_PERSISTENCE"),
]


def tokenize(text: str) -> Set[str]:
    return {t for t in re.findall(r"[a-z0-9_]+", text.lower()) if len(t) > 1 and t not in STOP_WORDS}


def jaccard(a: Set[str], b: Set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def scan_jsonl(path: str) -> int:
    rag_queries: List[Set[str]] = []
    duplicate_rag_hits = 0
    poison_hits = 0
    total_events = 0

    with open(path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            total_events += 1
            ev = json.loads(line)
            kind = ev.get("kind", "")
            text = str(ev.get("query") or ev.get("content") or ev.get("text") or "")

            if kind == "rag.retrieve" and text:
                toks = tokenize(text)
                if any(jaccard(toks, prev) >= 0.72 for prev in rag_queries):
                    duplicate_rag_hits += 1
                    print(f"[WARN] Line {lineno}: Duplicate RAG loop detected -> {text!r}")
                rag_queries.append(toks)

            for pat, label in POISON_PATTERNS:
                if re.search(pat, text, flags=re.IGNORECASE):
                    poison_hits += 1
                    print(f"[ALERT] Line {lineno}: Potential memory poisoning ({label}) -> {text[:90]!r}")

    print("\n=== agent-loop-guard Summary ===")
    print(f"Events scanned      : {total_events}")
    print(f"Duplicate RAG loops : {duplicate_rag_hits}")
    print(f"Poisoning flags     : {poison_hits}")
    if duplicate_rag_hits or poison_hits:
        print("\nTip: Estimate token waste free at https://tokens.sysadminplaybook.com")
        print("Full OTel Tracer + Memory Guard Kit (50% off w/ LAUNCH50): https://chengyu5.gumroad.com/l/agent-memory-otel-kit/LAUNCH50")
        return 1
    print("Clean trace! No loops or poisoning detected.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python agent_loop_guard.py <trace.jsonl>")
        sys.exit(2)
    sys.exit(scan_jsonl(sys.argv[1]))
