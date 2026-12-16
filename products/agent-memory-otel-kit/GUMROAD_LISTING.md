# Gumroad Listing — Agent Memory Guard & OpenTelemetry Trace Kit

- **Product Name**: Agent Memory Guard & OpenTelemetry Trace Kit (Zero-Dep Python + 5-Lesson Mini-Course)
- **Suggested Slug**: `agent-memory-otel-kit`
- **Target URL**: `https://chengyu5.gumroad.com/l/agent-memory-otel-kit`
- **Price**: `$19` (One-time purchase)
- **Cover Image**: `dist/cover-agent-memory-otel-kit.jpg`
- **Deliverable ZIP**: `dist/agent-memory-otel-kit-v1.0.zip`
- **Tags**: `ai agents`, `opentelemetry`, `llm observability`, `rag`, `ai security`, `python`, `finops`

## Gumroad Description (Copy & Paste)

Your APM dashboard says **200 OK**.
Meanwhile, inside that single request, your AI agent just ran the same RAG query **14 times**, burned **$0.84** in hidden reasoning tokens, and saved a prompt injection from a scraped webpage into your long-term vector memory.

Welcome to production AI agents in late 2026.

Most teams discover two brutal truths too late:
1. **Traditional APM is blind to agent loops** — you need OpenTelemetry GenAI trace-trees without wrestling 12 SDK dependencies.
2. **Vector DB != Memory** — without provenance trust tiers, TTL decay, and admission control, one poisoned tool output corrupts future sessions.

### What You Get ($19 One-Time)
- **5-Lesson Practical Mini-Course (`01-agent-memory-observability-playbook.md`)**: Concrete architecture & checklists for OTel GenAI tracing, 4-stage memory lifecycle, OWASP persistent memory defense, and RAG circuit breakers.
- **Zero-Dep OTel Agent Tracer (`src/otel_agent_tracer.py`)**: Emits OTLP-shaped JSONL spans, renders ASCII trace trees, and fires alerts on RAG loops, step overruns, and cost caps.
- **Memory Admission Guard (`src/memory_admission_guard.py`)**: Blocks untrusted web/MCP writes to policy/preference namespaces, scans for persistent memory poisoning patterns, enforces TTL decay, and supports instant session purges.
- **RAG Drift & Loop Detector (`src/rag_drift_detector.py`)**: Stops duplicate semantic queries and identical-chunk retrieval loops before they blow up your API bill.
- **Runnable Demo (`examples/run_demo.py`)**: Test all three guards locally in 5 seconds using Python stdlib only.

No subscriptions. No vendor lock-in. Copy the modules straight into your repo and ship safer, cheaper agents today.
