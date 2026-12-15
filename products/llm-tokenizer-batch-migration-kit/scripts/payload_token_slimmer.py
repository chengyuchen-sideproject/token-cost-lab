#!/usr/bin/env python3
"""
Payload Token Slimmer (Zero-Dependency, Python 3.9+)
Compresses bloated JSON arrays into compact pipe-delimited tables or strips
redundant Markdown/whitespace noise to save 30%-45% input tokens.
"""
import argparse
import json
import pathlib
import re
import sys


def slim_json_array(data: list, delimiter: str = "|") -> str:
    if not data or not all(isinstance(row, dict) for row in data):
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    keys = []
    for row in data:
        for k in row.keys():
            if k not in keys:
                keys.append(k)

    lines = [delimiter.join(keys)]
    for row in data:
        vals = []
        for k in keys:
            v = row.get(k, "")
            if isinstance(v, (dict, list)):
                v = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
            s = str(v).replace("\n", " ").replace(delimiter, "/")
            vals.append(s.strip())
        lines.append(delimiter.join(vals))
    return "\n".join(lines)


def slim_markdown(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"^[ \t]*[-*_]{3,}[ \t]*$", "", text, flags=re.M)
    text = re.sub(r"^[ \t]*\|?([ \t]*:?-{2,}:?[ \t]*\|)+[ \t]*:?-{2,}:?[ \t]*\|?[ \t]*$", "", text, flags=re.M)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    out = []
    prev_blank = False
    for ln in lines:
        if not ln:
            if not prev_blank:
                out.append("")
            prev_blank = True
        else:
            out.append(ln)
            prev_blank = False
    return "\n".join(out).strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description="Slim JSON or Markdown payloads for lower LLM token spend.")
    parser.add_argument("input", help="Input .json or .md/.txt file")
    parser.add_argument("--out", help="Optional output file path")
    parser.add_argument("--delimiter", default="|", help="Delimiter for JSON-to-table conversion (default: |)")
    args = parser.parse_args()

    src = pathlib.Path(args.input)
    if not src.exists():
        print(f"Error: file not found: {src}", file=sys.stderr)
        sys.exit(1)

    raw = src.read_text(encoding="utf-8")
    if src.suffix.lower() == ".json":
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            slimmed = slim_json_array(parsed, delimiter=args.delimiter) + "\n"
        else:
            slimmed = json.dumps(parsed, ensure_ascii=False, separators=(",", ":")) + "\n"
    else:
        slimmed = slim_markdown(raw)

    raw_len = max(1, len(raw))
    new_len = len(slimmed)
    saved_pct = (1.0 - new_len / raw_len) * 100.0

    if args.out:
        out_path = pathlib.Path(args.out)
        out_path.write_text(slimmed, encoding="utf-8")
        print(f"Wrote slimmed payload -> {out_path}")
    else:
        print(slimmed)

    print(
        f"[Slimmer] Chars: {raw_len:,} -> {new_len:,} | "
        f"Saved: {saved_pct:.1f}% (~{int(raw_len/3.2):,} -> ~{int(new_len/3.5):,} est. tokens)",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
