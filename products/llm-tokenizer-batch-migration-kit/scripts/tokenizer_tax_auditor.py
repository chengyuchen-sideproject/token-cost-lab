#!/usr/bin/env python3
"""
LLM Tokenizer Tax Auditor (Zero-Dependency, Python 3.9+)
Scans files or directories to estimate cross-provider token counts, CJK/JSON
tokenizer inflation ("Tokenizer Tax"), and monthly Sync vs. 50% Batch costs.
"""
import argparse
import json
import pathlib
import re
import sys

# Late-2026 baseline $/1M input rates
PROVIDERS = {
    "gpt-6.2-sol": {"input_per_1m": 2.00, "en_cpt": 4.0, "cjk_cpt": 1.55, "json_cpt": 3.3},
    "gpt-6-luna": {"input_per_1m": 0.10, "en_cpt": 4.0, "cjk_cpt": 1.55, "json_cpt": 3.3},
    "claude-sonnet-5.5": {"input_per_1m": 2.00, "en_cpt": 3.7, "cjk_cpt": 1.08, "json_cpt": 2.55},
    "claude-haiku-5.5": {"input_per_1m": 0.10, "en_cpt": 3.7, "cjk_cpt": 1.08, "json_cpt": 2.55},
    "gemini-4-argon": {"input_per_1m": 4.00, "en_cpt": 3.9, "cjk_cpt": 1.45, "json_cpt": 3.1},
    "gemini-3.8-flash-2027": {"input_per_1m": 1.50, "en_cpt": 3.9, "cjk_cpt": 1.45, "json_cpt": 3.1},
}

CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uac00-\ud7af]")
JSON_PUNCT_RE = re.compile(r'[\{\}\[\]":,]')


def analyze_text(text: str):
    total_chars = max(1, len(text))
    cjk_chars = len(CJK_RE.findall(text))
    json_punct = len(JSON_PUNCT_RE.findall(text))
    ws_chars = sum(1 for c in text if c in " \t")
    en_other = max(0, total_chars - cjk_chars - json_punct)

    results = {}
    for name, cfg in PROVIDERS.items():
        toks = (
            en_other / cfg["en_cpt"]
            + cjk_chars / cfg["cjk_cpt"]
            + json_punct / cfg["json_cpt"]
        )
        results[name] = max(1, int(round(toks)))

    baseline = results["gpt-6.2-sol"]
    claude_toks = results["claude-sonnet-5.5"]
    tax_ratio = claude_toks / max(1, baseline)
    return {
        "chars": total_chars,
        "cjk_pct": round(100.0 * cjk_chars / total_chars, 1),
        "json_punct_pct": round(100.0 * json_punct / total_chars, 1),
        "whitespace_pct": round(100.0 * ws_chars / total_chars, 1),
        "tokens": results,
        "tokenizer_tax_multiplier": round(tax_ratio, 2),
    }


def collect_files(target: pathlib.Path):
    if target.is_file():
        return [target]
    exts = {".txt", ".md", ".json", ".yaml", ".yml", ".csv", ".tsv", ".py", ".ts", ".js"}
    return sorted(p for p in target.rglob("*") if p.is_file() and p.suffix.lower() in exts)


def main():
    parser = argparse.ArgumentParser(description="Audit LLM Tokenizer Tax & Batch API savings.")
    parser.add_argument("path", help="File or directory to audit")
    parser.add_argument("--calls-per-day", type=int, default=1000, help="Estimated daily requests")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    target = pathlib.Path(args.path)
    if not target.exists():
        print(f"Error: path not found: {target}", file=sys.stderr)
        sys.exit(1)

    files = collect_files(target)
    if not files:
        print("No supported text/data files found.", file=sys.stderr)
        sys.exit(1)

    report = []
    monthly_calls = args.calls_per_day * 30
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        info = analyze_text(text)
        info["file"] = str(f)
        report.append(info)

    if args.json:
        print(json.dumps({"monthly_calls": monthly_calls, "files": report}, indent=2))
        return

    print(f"=== LLM Tokenizer Tax Audit ({monthly_calls:,} calls/month) ===\n")
    for item in report:
        flag = " [HIGH TOKENIZER TAX!]" if item["tokenizer_tax_multiplier"] >= 1.20 else ""
        print(f"File: {item['file']}{flag}")
        print(
            f"  Chars: {item['chars']:,} | CJK: {item['cjk_pct']}% | "
            f"JSON Punct: {item['json_punct_pct']}% | Whitespace: {item['whitespace_pct']}%"
        )
        print(f"  Tokenizer Tax Multiplier (Claude 5.5 vs o200k): {item['tokenizer_tax_multiplier']}x")
        for model, toks in item["tokens"].items():
            rate = PROVIDERS[model]["input_per_1m"]
            sync_usd = (toks * monthly_calls / 1_000_000) * rate
            batch_usd = sync_usd * 0.5
            print(
                f"    - {model:<22} ~{toks:>6,} tok/call | "
                f"Sync: ${sync_usd:>7.2f}/mo | 50% Batch: ${batch_usd:>7.2f}/mo"
            )
        print()


if __name__ == "__main__":
    main()
