"""Practice Lab: Legacy 2025/2026 Support & Audio Bot (intentionally contains retiring models)."""

import os

DEFAULT_CHAT_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
FALLBACK_RAG_MODEL = "gemini-3.8-flash-001"
VOICE_MODEL = "tts-1-hd"
LEGACY_CLASSIFIER = "ft:gpt-4o-mini-2024-07-18:acme-inc:ticket-triage:9abc123"


def build_request(prompt: str) -> dict:
    return {
        "model": DEFAULT_CHAT_MODEL,
        "cache_ttl_seconds": 120,
        "messages": [{"role": "user", "content": prompt}],
    }
