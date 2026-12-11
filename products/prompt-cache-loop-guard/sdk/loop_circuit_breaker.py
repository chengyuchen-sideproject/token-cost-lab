"""
loop_circuit_breaker.py — Drop-in zero-dependency Agent Loop & Budget Circuit Breaker.

Prevents autonomous AI agents from burning $50–$250 overnight in infinite retry loops.
Enforces hard caps on:
  - max_turns (LLM round trips per task)
  - max_usd (dollar ceiling per task)
  - max_input_tokens (cumulative context ceiling)
  - max_identical_tool_calls (consecutive identical tool+args loop detector)
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


class AgentBudgetExceeded(RuntimeError):
    """Raised when an agent task trips any cost, turn, or retry-loop circuit breaker."""


@dataclass
class AgentBudgetGuard:
    task_id: str
    max_turns: int = 12
    max_usd: float = 0.50
    max_input_tokens: int = 250_000
    max_identical_tool_calls: int = 3
    input_usd_per_1m: float = 3.00
    cached_input_usd_per_1m: float = 0.30
    output_usd_per_1m: float = 15.00

    turns: int = 0
    total_input_tokens: int = 0
    total_cached_tokens: int = 0
    total_output_tokens: int = 0
    total_usd: float = 0.0
    _last_tool_sig: Optional[str] = field(default=None, init=False, repr=False)
    _repeat_count: int = field(default=0, init=False, repr=False)

    def record_turn(
        self,
        *,
        input_tokens: int,
        output_tokens: int,
        cached_input_tokens: int = 0,
        tool_name: Optional[str] = None,
        tool_args: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Record one LLM turn and trip the circuit breaker if any limit is exceeded."""
        self.turns += 1
        cached = min(cached_input_tokens, input_tokens)
        uncached = max(input_tokens - cached, 0)

        turn_usd = (
            (uncached / 1_000_000) * self.input_usd_per_1m
            + (cached / 1_000_000) * self.cached_input_usd_per_1m
            + (output_tokens / 1_000_000) * self.output_usd_per_1m
        )

        self.total_input_tokens += input_tokens
        self.total_cached_tokens += cached
        self.total_output_tokens += output_tokens
        self.total_usd += turn_usd

        if tool_name:
            sig_payload = json.dumps({"tool": tool_name, "args": tool_args or {}}, sort_keys=True)
            sig = hashlib.sha256(sig_payload.encode("utf-8")).hexdigest()[:16]
            if sig == self._last_tool_sig:
                self._repeat_count += 1
            else:
                self._last_tool_sig = sig
                self._repeat_count = 1
            if self._repeat_count >= self.max_identical_tool_calls:
                raise AgentBudgetExceeded(
                    f"[{self.task_id}] Loop breaker tripped: tool '{tool_name}' called "
                    f"{self._repeat_count}x consecutively with identical args (spent ${self.total_usd:.4f})."
                )

        if self.turns > self.max_turns:
            raise AgentBudgetExceeded(
                f"[{self.task_id}] Turn limit exceeded: {self.turns}/{self.max_turns} turns."
            )

        if self.total_input_tokens > self.max_input_tokens:
            raise AgentBudgetExceeded(
                f"[{self.task_id}] Input token ceiling exceeded: {self.total_input_tokens:,}/{self.max_input_tokens:,}."
            )

        if self.total_usd > self.max_usd:
            raise AgentBudgetExceeded(
                f"[{self.task_id}] Dollar budget exceeded: ${self.total_usd:.4f} > ${self.max_usd:.4f}."
            )

        hit_rate = (self.total_cached_tokens / self.total_input_tokens * 100.0) if self.total_input_tokens else 0.0
        return {
            "task_id": self.task_id,
            "turns": self.turns,
            "total_usd": round(self.total_usd, 4),
            "cache_hit_rate_pct": round(hit_rate, 1),
        }


if __name__ == "__main__":
    guard = AgentBudgetGuard(task_id="demo-pr-fix", max_turns=8, max_usd=0.25, max_identical_tool_calls=3)
    try:
        for i in range(5):
            status = guard.record_turn(
                input_tokens=12_000,
                cached_input_tokens=10_000,
                output_tokens=400,
                tool_name="run_pytest",
                tool_args={"path": "tests/test_auth.py"},
            )
            print("Turn OK:", status)
    except AgentBudgetExceeded as exc:
        print("CIRCUIT BREAKER TRIPPED:", exc)
