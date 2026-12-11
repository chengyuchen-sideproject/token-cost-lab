"""
Practice Lab — Intentionally broken prompt builder & agent loop.
Run: python tools/cache_lint.py practice-lab/broken_prompt_builder.py
"""

import json
import uuid
from datetime import datetime


def build_agent_messages(user_id: str, rag_context: str, tool_schemas: dict, enabled_tools: list):
    # BUG 1 (CACHE-001): Live timestamp inside static system prompt
    now = datetime.now().isoformat()
    # BUG 2 (CACHE-002): Random UUID inside system prompt
    trace_id = str(uuid.uuid4())
    # BUG 3 (CACHE-003): json.dumps without sort_keys=True
    serialized_tools = json.dumps(tool_schemas)
    # BUG 4 (CACHE-006): Unsorted set iteration for tools
    unique_tools = list(set(enabled_tools))

    system_prompt = (
        f"Trace: {trace_id} | Time: {now}\n"
        f"You are an autonomous coding assistant.\n"
        f"Tools: {unique_tools}\nSchema: {serialized_tools}"
    )

    return [
        {"role": "system", "content": f"User {user_id}: {system_prompt}"},
        {"role": "user", "content": f"{rag_context}\nPlease fix the failing test."},
    ]


def run_agent_forever(client, messages):
    # BUG 5 (CACHE-008): Unbounded while True loop with no budget guard
    while True:
        response = client.messages.create(model="claude-sonnet-4-5", messages=messages)
        if response.stop_reason == "end_turn":
            return response
