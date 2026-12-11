# Lesson 4: CI FinOps Gate & Weekly Log Auditing

## Step 1: Block Cache-Busting PRs Automatically
Copy `ci/prompt-cache-guard.yml` into `.github/workflows/prompt-cache-guard.yml` in your repo.
Every Pull Request that touches your prompt builders or agent loops will be scanned in **< 0.2 seconds** with **$0 LLM tokens**.

## Step 2: Audit Production Traces in 1 Command
Log each LLM API call as one JSON line (`task_id`, `model`, `input_tokens`, `cached_input_tokens`, `output_tokens`, `tool_call`). Then run:

```bash
python tools/loop_audit.py practice-lab/sample_agent_logs.jsonl
```

You will immediately see:
- Your real **Prompt Cache Hit Rate (%)**
- Exact **USD wasted** versus an 80% cache-hit baseline
- Every **runaway / stuck agent task** that repeated the same tool call

## Weekly 5-Minute FinOps Ritual
1. Run `loop_audit.py` on last week's production traces.
2. Any task with Cache Hit Rate < 70% -> run `cache_lint.py` on its prompt builder.
3. Any task flagged in `runaway_tasks` -> tighten `max_turns` and `max_identical_tool_calls` in `AgentBudgetGuard`.
