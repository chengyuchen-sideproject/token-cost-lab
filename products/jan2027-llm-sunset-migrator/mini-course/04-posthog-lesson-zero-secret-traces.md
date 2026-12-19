# Module 4: The PostHog Dec 2026 Breach Lesson — Zero-Secret LLM Traces

## What Happened in December 2026 (And Why It Hits Indie Devs Too)

In December 2026, an attacker chained a bug in PostHog's MCP server with a legacy endpoint vulnerability and scraped 14 days of internal query logs and AI traces. Their haul: **329 live third-party AI provider API keys** (OpenAI, Anthropic, Google, Groq, OpenRouter, xAI) that users and developers had accidentally sent in plaintext inside prompts, chat debugging sessions, and trace payloads.

Every time you debug a failing migration by pasting a `curl` command, `.env` snippet, or stack trace into an LLM or MCP tool, that secret can persist inside third-party observability logs for weeks.

## Drop-In 15-Line Trace Redaction Middleware (Python)

Wrap **every** outgoing prompt logger, OpenTelemetry exporter, and MCP tool payload with this zero-dependency redactor before data ever leaves your server:

```python
import re

SECRET_PATTERNS = [
    re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-or-v1-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxai-[A-Za-z0-9]{20,}\b"),
    re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._-]+"),
]

def redact_trace_text(text: str) -> str:
    cleaned = text
    for pat in SECRET_PATTERNS:
        cleaned = pat.sub("[REDACTED_API_KEY]", cleaned)
    return cleaned
```

## 3 Rules Before You Ship Any MCP Server or Trace Pipeline

1. **Redact at the Producer, Not the Viewer**: Never rely on your observability vendor's dashboard masking; strip keys *before* JSON serialization.
2. **Scope MCP Servers to Read-Only Least Privilege**: Never point an MCP server at production credentials or unsegmented multi-tenant SQL endpoints.
3. **Run `sunset_repo_scanner.py --fail-on-secret` in CI**: Catch accidental key leaks in both source files and committed `.jsonl` fixture logs before merge.
