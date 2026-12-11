"""
Practice Lab — Reference fixed prompt builder & bounded agent loop.
Run: python tools/cache_lint.py practice-lab/fixed_prompt_builder.py
"""

import json
from sdk.loop_circuit_breaker import AgentBudgetGuard, AgentBudgetExceeded


STATIC_SYSTEM_PROMPT = (
    "You are an autonomous coding assistant.\n"
    "Follow repository conventions, produce minimal diffs, and verify tests."
)


def build_agent_messages(
    user_id: str,
    today_date: str,
    rag_context: str,
    tool_schemas: dict,
    enabled_tools: list,
):
    # Deterministic JSON & sorted tool list keep prefix 100% cacheable
    serialized_tools = json.dumps(tool_schemas, sort_keys=True, separators=(",", ":"))
    ordered_tools = sorted(set(enabled_tools))

    static_prefix = (
        f"{STATIC_SYSTEM_PROMPT}\n"
        f"Tools: {ordered_tools}\n"
        f"Schema: {serialized_tools}"
    )

    return [
        {"role": "system", "content": static_prefix},
        {
            "role": "user",
            "content": (
                f"User: {user_id} | Date: {today_date}\n"
                f"Context:\n{rag_context}\n\n"
                "Please fix the failing test."
            ),
        },
    ]


def run_bounded_agent(client, task_id: str, messages):
    guard = AgentBudgetGuard(task_id=task_id, max_turns=10, max_usd=0.35, max_identical_tool_calls=3)
    for _ in range(10):
        response = client.messages.create(model="claude-sonnet-4-5", messages=messages)
        try:
            guard.record_turn(
                input_tokens=response.usage.input_tokens,
                cached_input_tokens=getattr(response.usage, "cache_read_input_tokens", 0),
                output_tokens=response.usage.output_tokens,
                tool_name=getattr(response, "tool_name", None),
                tool_args=getattr(response, "tool_args", None),
            )
        except AgentBudgetExceeded:
            return None
        if response.stop_reason == "end_turn":
            return response
    return None
