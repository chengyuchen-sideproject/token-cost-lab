# Agent Memory Guard & OpenTelemetry Trace Kit (v1.0)

Zero-dependency Python guardrails + 5-lesson practical mini-course for engineers running multi-step LLM agents in production.

## What Is Inside
- `01-agent-memory-observability-playbook.md` — 5-lesson practical guide covering OTel GenAI trace-trees, Memory Lifecycle Admission Control, OWASP Persistent Memory Poisoning defense, and RAG loop circuit breakers.
- `src/otel_agent_tracer.py` — Zero-dep OpenTelemetry GenAI / OpenInference-shaped trajectory tracer with OTLP JSONL export, ASCII trace tree renderer, and hard cost/step/RAG alerts.
- `src/memory_admission_guard.py` — Provenance trust-tier gatekeeper, persistent memory poisoning scanner, TTL expiration, deduplication, and surgical session purge.
- `src/rag_drift_detector.py` — Jaccard query-similarity and chunk-overlap circuit breaker that stops silent 14x duplicate RAG searches.
- `examples/run_demo.py` — Runnable end-to-end simulation you can execute right now.

## Quick Start
```bash
python examples/run_demo.py
```
Requires Python 3.9+ (stdlib only — zero `pip install` needed).

---
Built by [TokenCostLab by SysAdminPlaybook](https://tokens.sysadminplaybook.com)
