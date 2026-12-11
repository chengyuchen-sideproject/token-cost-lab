# Gumroad Listing Copy — Prompt Cache & Agent Loop Guard

## Product Name
LLM Prompt Cache Debugger & Agent Loop Budget Guard (CLI Kit + 4-Lesson Mini-Course)

## Custom URL Slug
`prompt-cache-loop-guard`
(Target URL: `https://chengyu5.gumroad.com/l/prompt-cache-loop-guard`)

## Price
**$17** (one-time payment, lifetime updates, 7-day no-questions-asked refund)
Early-bird discount code: **`CACHE40`** (40% off -> $10.20)

## Short Summary / Tagline
Stop one timestamp or unsorted JSON key from quietly killing 90% of your LLM prompt caching savings — and stop stuck AI agent retry loops from burning $250 overnight. Zero-dependency Python/Node.js CLI tools + circuit breaker SDK + 4-lesson mini-course.

## Full Description
Every frontier LLM API (Anthropic Claude, OpenAI GPT-5, Google Gemini) promises **75%–90% off cached input tokens**.

Yet in production, most teams see **<15% cache hit rates** — and autonomous coding/ops agents routinely get stuck in 30x token retry loops overnight.

Why? Because prefix caching is **exact byte-for-byte from token 0**. One `datetime.now()`, one `uuid4()`, one unsorted `json.dumps(tool_schema)`, or one dynamic RAG snippet placed above your static rules silently destroys your entire discount.

**Prompt Cache & Agent Loop Guard** fixes both problems in under 5 minutes with **$0 extra tokens and zero external dependencies**.

### What You Get (Instant ZIP Download)
1. **`cache_lint.py` — Zero-Dep Static Prompt Cache Auditor**
   - Scans Python, JS/TS, and prompt files in <0.2s for 8 silent cache killers (`datetime.now()`, `uuid4()`, unsorted `json.dumps()`, `set()` tool ordering, per-user vars in `system`, RAG-before-rules, unbounded `while True:` loops).
   - Supports `--json` and `--strict` flags for CI pipelines.
2. **`loop_audit.py` — Agent Trace & Cache-Waste FinOps Auditor**
   - Point it at your JSONL API logs to instantly see real Cache Hit Rate %, exact dollars wasted vs. an 80% cache baseline, and every stuck/runaway agent task.
3. **`AgentBudgetGuard` Circuit Breaker SDK (Python + Node.js ESM)**
   - Drop-in zero-dependency guardrails enforcing `max_turns`, `max_usd`, `max_input_tokens`, and consecutive identical tool-call loop detection.
4. **GitHub Actions CI Gate (`prompt-cache-guard.yml`)**
   - Automatically blocks PRs that introduce cache-busting code or unbounded agent loops.
5. **4-Lesson Hands-On Mini-Course + Practice Lab**
   - Lesson 1: How Prefix Prompt Caching Actually Works (Anthropic / OpenAI / Gemini)
   - Lesson 2: The 8 Silent Prompt-Cache Killers (Before & After Refactors)
   - Lesson 3: Stopping 30x Token Runaway Loops with Circuit Breakers
   - Lesson 4: CI FinOps Gate & Weekly 5-Minute Log Auditing
   - Includes `broken_prompt_builder.py`, `fixed_prompt_builder.py`, and `sample_agent_logs.jsonl` so you can run every tool immediately.

### Who This Is For
- Indie hackers & solo devs paying $50–$500/mo in LLM API bills
- Engineers building multi-step AI coding, QA, or ops agents
- FinOps / platform teams trying to bring non-deterministic agent token bills under control

### FAQ
- **Does it require pip install or npm install?** No. 100% Python 3.10+ standard library and Node.js 18+ built-ins.
- **Can I use it in commercial/client repos?** Yes, MIT licensed for unlimited personal and commercial projects.
- **Refund policy?** 7-day no-questions-asked refund if it doesn't save you more than $17 on your very next API bill.

## Tags
`llm`, `finops`, `prompt-caching`, `ai-agents`, `developer-tools`, `python`, `nodejs`, `cost-optimization`
