"""
Zero-Dependency OpenTelemetry GenAI Agent Trajectory Tracer.
Emits OTLP-compatible JSONL spans and detects silent RAG loops & cost spikes.
"""

import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class AgentSpan:
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    name: str
    kind: str  # agent.run | llm.call | rag.retrieve | tool.exec | memory.write
    start_time_ns: int
    end_time_ns: int = 0
    status: str = "OK"
    attributes: Dict[str, Any] = field(default_factory=dict)

    @property
    def duration_ms(self) -> float:
        if self.end_time_ns <= self.start_time_ns:
            return 0.0
        return round((self.end_time_ns - self.start_time_ns) / 1_000_000, 2)


class OtelAgentTracer:
    def __init__(
        self,
        service_name: str = "ai-agent-service",
        max_steps: int = 12,
        max_cost_usd: float = 0.25,
        max_rag_calls: int = 4,
    ):
        self.service_name = service_name
        self.trace_id = uuid.uuid4().hex
        self.max_steps = max_steps
        self.max_cost_usd = max_cost_usd
        self.max_rag_calls = max_rag_calls
        self.spans: List[AgentSpan] = []
        self.alerts: List[Dict[str, Any]] = []
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost_usd = 0.0
        self.rag_calls = 0

    def start_span(
        self,
        name: str,
        kind: str,
        parent_span_id: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None,
    ) -> AgentSpan:
        span = AgentSpan(
            trace_id=self.trace_id,
            span_id=uuid.uuid4().hex[:16],
            parent_span_id=parent_span_id,
            name=name,
            kind=kind,
            start_time_ns=time.time_ns(),
            attributes=attributes or {},
        )
        span.attributes.setdefault("service.name", self.service_name)
        self.spans.append(span)
        return span

    def end_span(
        self,
        span: AgentSpan,
        status: str = "OK",
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost_usd: float = 0.0,
        extra_attributes: Optional[Dict[str, Any]] = None,
    ) -> None:
        span.end_time_ns = time.time_ns()
        span.status = status
        if extra_attributes:
            span.attributes.update(extra_attributes)

        if input_tokens or output_tokens:
            span.attributes["gen_ai.usage.input_tokens"] = input_tokens
            span.attributes["gen_ai.usage.output_tokens"] = output_tokens
            self.total_input_tokens += input_tokens
            self.total_output_tokens += output_tokens

        if cost_usd > 0:
            span.attributes["gen_ai.usage.cost_usd"] = round(cost_usd, 6)
            self.total_cost_usd += cost_usd

        if span.kind == "rag.retrieve":
            self.rag_calls += 1
            if self.rag_calls > self.max_rag_calls:
                self._add_alert(
                    "EXCESSIVE_RAG_LOOP",
                    f"RAG call count ({self.rag_calls}) exceeded budget ({self.max_rag_calls})",
                    span.span_id,
                )

        if len(self.spans) > self.max_steps:
            self._add_alert(
                "STEP_BUDGET_EXCEEDED",
                f"Span count ({len(self.spans)}) exceeded max_steps ({self.max_steps})",
                span.span_id,
            )

        if self.total_cost_usd > self.max_cost_usd:
            self._add_alert(
                "COST_BUDGET_EXCEEDED",
                f"Trace cost (${self.total_cost_usd:.4f}) exceeded cap (${self.max_cost_usd:.4f})",
                span.span_id,
            )

    def _add_alert(self, code: str, message: str, span_id: str) -> None:
        if not any(a["code"] == code and a["span_id"] == span_id for a in self.alerts):
            self.alerts.append({"code": code, "message": message, "span_id": span_id})

    def export_jsonl(self, filepath: str) -> None:
        with open(filepath, "w", encoding="utf-8") as f:
            for s in self.spans:
                record = asdict(s)
                record["duration_ms"] = s.duration_ms
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def summary(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "service": self.service_name,
            "total_spans": len(self.spans),
            "rag_calls": self.rag_calls,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "alert_count": len(self.alerts),
            "alerts": self.alerts,
        }

    def render_ascii_tree(self) -> str:
        lines = [f"Trace {self.trace_id[:12]} | Cost: ${self.total_cost_usd:.4f} | Alerts: {len(self.alerts)}"]
        for s in self.spans:
            indent = "  " if s.parent_span_id else ""
            lines.append(
                f"{indent}[{s.status}] {s.kind} :: {s.name} ({s.duration_ms}ms)"
            )
        if self.alerts:
            lines.append("--- ALERTS ---")
            for a in self.alerts:
                lines.append(f"  ! {a['code']}: {a['message']}")
        return "\n".join(lines)
