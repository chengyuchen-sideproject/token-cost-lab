# Lesson 2: The 8 Silent Prompt-Cache Killers (Before & After)

These are the exact bugs that turn a $30/mo agent into a $280/mo bill:

1. **`CACHE-001` — Live Timestamps in System Prompt**
   - *Bad:* `f"You are a senior dev. Current time: {datetime.now().isoformat()}"`
   - *Good:* Keep system prompt static; pass timestamp in the trailing user message (or round to `YYYY-MM-DD`).
2. **`CACHE-002` — UUID / Trace IDs in System Prompt**
   - *Bad:* Injecting `uuid4()` or `request_id` into instructions for logging.
   - *Good:* Put trace IDs in HTTP headers or API `metadata`.
3. **`CACHE-003` — Unsorted `json.dumps()` on Schemas / Examples**
   - *Bad:* `json.dumps(tool_schema)`
   - *Good:* `json.dumps(tool_schema, sort_keys=True, separators=(",", ":"))`
4. **`CACHE-004` — Per-User / Session Variables in `role: system`**
   - *Bad:* `{"role": "system", "content": f"User {user_id} prefers concise replies..."}`
   - *Good:* Keep `system` shared across all users; move user preferences into a trailing context block.
5. **`CACHE-005` — Dynamic RAG Chunks Placed Before Static Rules**
   - *Bad:* Prepending retrieved docs before your 3,000-token rubric.
   - *Good:* Put static rubric first, cache breakpoint second, retrieved docs last.
6. **`CACHE-006` — Iterating Over Python `set()` for Tools/Rules**
   - *Bad:* `list(set(enabled_tools))` (hash randomization changes order every process restart!)
   - *Good:* `sorted(set(enabled_tools))`
7. **`CACHE-007` — Breakpoint Below Minimum Token Threshold**
   - *Fix:* Ensure the cached prefix is >= 1,024 tokens (or 2,048–4,096 for Opus/Haiku).
8. **`CACHE-008` — Unbounded `while True:` Agent Retry Loops**
   - *Fix:* Wrap every agent loop in `AgentBudgetGuard` (covered in Lesson 3).

## Hands-On Lab
Compare `practice-lab/broken_prompt_builder.py` with `practice-lab/fixed_prompt_builder.py`, then verify:
```bash
python tools/cache_lint.py practice-lab/fixed_prompt_builder.py
```
Expected result: `PASS: No prompt-cache killers or unbounded agent loops detected.`
