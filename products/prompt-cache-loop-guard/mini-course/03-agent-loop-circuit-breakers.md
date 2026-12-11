# Lesson 3: Stopping 30x Token Runaway Loops with Circuit Breakers

## Why Autonomous Agents Blow Budgets Overnight
A single-turn chatbot call costs ~$0.005. An autonomous agent running an iterative plan-act-observe loop re-sends the growing conversation history on **every single turn**:
- Turn 1: 10k input tokens
- Turn 5: 35k input tokens
- Turn 15 (stuck retrying a failing shell command or flaky DOM selector): **120k input tokens per turn**

Without hard guardrails, one stuck background task consumes **1.5M+ input tokens** before anyone notices.

## The 4-Layer Circuit Breaker (`sdk/loop_circuit_breaker.py` & `.mjs`)
Wrap every agent execution loop with `AgentBudgetGuard`:

```python
from sdk.loop_circuit_breaker import AgentBudgetGuard, AgentBudgetExceeded

guard = AgentBudgetGuard(
    task_id="issue-412",
    max_turns=10,
    max_usd=0.40,
    max_input_tokens=200_000,
    max_identical_tool_calls=3,
)

for step in range(20):
    resp = call_llm(...)
    try:
        status = guard.record_turn(
            input_tokens=resp.usage.input_tokens,
            cached_input_tokens=resp.usage.cache_read_input_tokens,
            output_tokens=resp.usage.output_tokens,
            tool_name=resp.tool_name,
            tool_args=resp.tool_args,
        )
    except AgentBudgetExceeded as exc:
        notify_human(f"Agent halted safely: {exc}")
        break
```

Run the built-in demo right now:
```bash
python sdk/loop_circuit_breaker.py
```
Notice how the circuit breaker stops the stuck `run_pytest` loop on turn 3 at **$0.03** instead of letting it burn $20+.
