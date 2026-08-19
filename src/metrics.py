"""Token and latency tracking for Part D cost reporting."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class QueryMetrics:
    input_tokens: int = 0
    output_tokens: int = 0
    latency_seconds: float = 0.0
    embedding_tokens: int = 0


@dataclass
class MetricsStore:
    """Accumulates per-query metrics across a session."""

    queries: list[QueryMetrics] = field(default_factory=list)

    def add(self, metric: QueryMetrics) -> None:
        self.queries.append(metric)

    def summary(self) -> dict:
        if not self.queries:
            return {
                "query_count": 0,
                "avg_input_tokens": 0,
                "avg_output_tokens": 0,
                "avg_latency_seconds": 0.0,
            }

        count = len(self.queries)
        return {
            "query_count": count,
            "avg_input_tokens": round(
                sum(q.input_tokens for q in self.queries) / count, 1
            ),
            "avg_output_tokens": round(
                sum(q.output_tokens for q in self.queries) / count, 1
            ),
            "avg_latency_seconds": round(
                sum(q.latency_seconds for q in self.queries) / count, 3
            ),
        }


METRICS = MetricsStore()
