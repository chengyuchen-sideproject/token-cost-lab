#!/usr/bin/env python3
"""
50% Batch API JSONL Orchestrator (Zero-Dependency, Python 3.9+)
Converts a JSON array of tasks into provider-ready Batch API JSONL files for
OpenAI, Anthropic Message Batches, or Gemini Batch, with frozen system prefix
support and 50% discount cost projections.
"""
import argparse
import json
import pathlib
import sys

DEFAULT_SYSTEM = (
    "You are a strict data classifier. Return ONLY minified JSON: "
    '{"category":"billing|bug|feature|other","urgency":1-5,"action":"<=12 words"}'
)

MODEL_RATES = {
    "gpt-6.2-sol": (2.00, 10.00),
    "gpt-6-luna": (0.10, 0.50),
    "claude-sonnet-5.5": (2.00, 10.00),
    "claude-haiku-5.5": (0.10, 0.50),
    "gemini-4-argon": (4.00, 20.00),
    "gemini-3.8-flash-2027": (1.50, 7.50),
}


def build_record(provider: str, model: str, custom_id: str, system_prompt: str, user_text: str):
    if provider == "openai":
        return {
            "custom_id": custom_id,
            "method": "POST",
            "url": "/v1/chat/completions",
            "body": {
                "model": model,
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_text},
                ],
            },
        }
    if provider == "anthropic":
        return {
            "custom_id": custom_id,
            "params": {
                "model": model,
                "max_tokens": 256,
                "system": [
                    {
                        "type": "text",
                        "text": system_prompt,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                "messages": [{"role": "user", "content": user_text}],
            },
        }
    if provider == "gemini":
        return {
            "key": custom_id,
            "request": {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_text}]}],
            },
        }
    raise ValueError(f"Unsupported provider: {provider}")


def main():
    parser = argparse.ArgumentParser(description="Build 50%-off Batch API JSONL payloads.")
    parser.add_argument("input_json", help="Path to JSON array of records")
    parser.add_argument("--provider", choices=["openai", "anthropic", "gemini"], required=True)
    parser.add_argument("--model", default="gpt-6.2-sol", help="Target model name")
    parser.add_argument("--system-file", help="Optional path to frozen system prompt file")
    parser.add_argument("--out", required=True, help="Output .jsonl file path")
    parser.add_argument("--est-output-tokens", type=int, default=60, help="Estimated output tokens per item")
    args = parser.parse_args()

    src = pathlib.Path(args.input_json)
    records = json.loads(src.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        print("Error: input JSON must be an array of objects.", file=sys.stderr)
        sys.exit(1)

    system_prompt = (
        pathlib.Path(args.system_file).read_text(encoding="utf-8").strip()
        if args.system_file
        else DEFAULT_SYSTEM
    )

    lines = []
    total_input_chars = 0
    for idx, item in enumerate(records, start=1):
        cid = str(item.get("ticket_id") or item.get("id") or f"item-{idx:05d}")
        compact_user = json.dumps(item, ensure_ascii=False, separators=(",", ":"))
        total_input_chars += len(system_prompt) + len(compact_user)
        rec = build_record(args.provider, args.model, cid, system_prompt, compact_user)
        lines.append(json.dumps(rec, ensure_ascii=False))

    out_path = pathlib.Path(args.out)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    in_toks = int(total_input_chars / 3.5)
    out_toks = len(records) * args.est_output_tokens
    in_rate, out_rate = MODEL_RATES.get(args.model, (2.00, 10.00))
    sync_cost = (in_toks / 1_000_000) * in_rate + (out_toks / 1_000_000) * out_rate
    batch_cost = sync_cost * 0.5

    print(f"Wrote {len(lines)} {args.provider} batch jobs -> {out_path}")
    print(
        f"Est. Tokens: {in_toks:,} in / {out_toks:,} out | "
        f"Sync: ${sync_cost:.4f} -> 50% Batch: ${batch_cost:.4f} (Saved ${sync_cost - batch_cost:.4f})"
    )


if __name__ == "__main__":
    main()
