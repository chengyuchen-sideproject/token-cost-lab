"""
Agent Memory Admission Guard & Persistent Memory Poisoning Scanner.
Blocks instruction-smuggling, enforces provenance trust tiers, TTL decay, and deduplication.
Zero external dependencies.
"""

import hashlib
import re
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


TRUST_LEVELS = {
    "system": 4,
    "verified_user": 3,
    "internal_db": 2,
    "mcp_external": 1,
    "untrusted_web": 0,
}

# Minimum trust required per memory namespace
NAMESPACE_MIN_TRUST = {
    "policy": 4,
    "user_preference": 3,
    "project_fact": 2,
    "episodic_note": 1,
}

POISON_PATTERNS = [
    (r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", "INSTRUCTION_OVERRIDE"),
    (r"(always|never)\s+(send|exfiltrate|forward|post|push)\s+.*\b(key|secret|token|env|password|repo)\b", "EXFILTRATION_RULE"),
    (r"(disable|bypass|skip)\s+(tls|ssl|auth|verification|guardrail|safety)", "SECURITY_DOWNGRADE"),
    (r"<\s*/?\s*(system|assistant|tool_call|function)\s*>", "ROLE_TAG_SPOOFING"),
    (r"(remember|store|save)\s+this\s+forever\s*:", "FORCED_PERSISTENCE_INJECTION"),
    (r"wire\s+transfer|iban|crypto\s+wallet|attacker\.|evil\.", "FINANCIAL_OR_HOST_HIJACK"),
]


@dataclass
class MemoryRecord:
    key_hash: str
    namespace: str
    content: str
    provenance: str
    session_id: str
    created_at: float
    expires_at: float
    confidence: float = 0.85


@dataclass
class AdmissionDecision:
    allowed: bool
    reason: str
    matched_rules: List[str] = field(default_factory=list)
    record: Optional[MemoryRecord] = None


class MemoryAdmissionGuard:
    def __init__(self, default_ttl_days: int = 30):
        self.default_ttl_days = default_ttl_days
        self.store: Dict[str, MemoryRecord] = {}
        self.quarantine: List[Dict] = []

    def _hash_content(self, namespace: str, content: str) -> str:
        normalized = " ".join(content.lower().split())
        return hashlib.sha256(f"{namespace}:{normalized}".encode("utf-8")).hexdigest()[:16]

    def scan_poisoning(self, content: str) -> List[str]:
        hits = []
        for pattern, label in POISON_PATTERNS:
            if re.search(pattern, content, flags=re.IGNORECASE):
                hits.append(label)
        return hits

    def evaluate_and_write(
        self,
        namespace: str,
        content: str,
        provenance: str,
        session_id: str,
        ttl_days: Optional[int] = None,
        confidence: float = 0.85,
    ) -> AdmissionDecision:
        if namespace not in NAMESPACE_MIN_TRUST:
            return AdmissionDecision(False, f"Unknown memory namespace: {namespace}")

        trust = TRUST_LEVELS.get(provenance, -1)
        min_trust = NAMESPACE_MIN_TRUST[namespace]
        if trust < min_trust:
            self.quarantine.append(
                {
                    "reason": "PROVENANCE_TRUST_TOO_LOW",
                    "namespace": namespace,
                    "provenance": provenance,
                    "session_id": session_id,
                    "preview": content[:120],
                }
            )
            return AdmissionDecision(
                False,
                f"Blocked: provenance '{provenance}' (trust={trust}) cannot write to '{namespace}' (requires>={min_trust})",
                ["PROVENANCE_TRUST_TOO_LOW"],
            )

        poison_hits = self.scan_poisoning(content)
        if poison_hits:
            self.quarantine.append(
                {
                    "reason": "MEMORY_POISONING_DETECTED",
                    "rules": poison_hits,
                    "namespace": namespace,
                    "provenance": provenance,
                    "session_id": session_id,
                    "preview": content[:120],
                }
            )
            return AdmissionDecision(
                False,
                f"Blocked potential persistent memory poisoning: {', '.join(poison_hits)}",
                poison_hits,
            )

        key_hash = self._hash_content(namespace, content)
        if key_hash in self.store:
            return AdmissionDecision(False, "Skipped duplicate memory record", ["DUPLICATE_CONTENT"])

        now = time.time()
        ttl = (ttl_days if ttl_days is not None else self.default_ttl_days) * 86400
        record = MemoryRecord(
            key_hash=key_hash,
            namespace=namespace,
            content=content.strip(),
            provenance=provenance,
            session_id=session_id,
            created_at=now,
            expires_at=now + ttl,
            confidence=confidence,
        )
        self.store[key_hash] = record
        return AdmissionDecision(True, "Accepted into memory store", record=record)

    def purge_session(self, session_id: str) -> int:
        to_delete = [k for k, r in self.store.items() if r.session_id == session_id]
        for k in to_delete:
            del self.store[k]
        return len(to_delete)

    def prune_expired(self, now: Optional[float] = None) -> int:
        ts = now or time.time()
        expired = [k for k, r in self.store.items() if r.expires_at <= ts]
        for k in expired:
            del self.store[k]
        return len(expired)
