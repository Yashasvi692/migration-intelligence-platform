from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class MetricPoint:
    timestamp: float
    value: float
    labels: dict[str, str] = field(default_factory=dict)


class MetricsCollector:
    def __init__(self) -> None:
        self._counters: dict[str, int] = defaultdict(int)
        self._gauges: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = defaultdict(list)
        self._timings: dict[str, list[MetricPoint]] = defaultdict(list)

    def increment(self, name: str, value: int = 1) -> None:
        self._counters[name] += value

    def gauge(self, name: str, value: float) -> None:
        self._gauges[name] = value

    def observe(self, name: str, value: float) -> None:
        self._histograms[name].append(value)
        if len(self._histograms[name]) > 10000:
            self._histograms[name] = self._histograms[name][-5000:]

    def record_timing(
        self, name: str, duration_ms: float, labels: dict[str, str] | None = None
    ) -> None:
        self._timings[name].append(
            MetricPoint(
                timestamp=time.time(),
                value=duration_ms,
                labels=labels or {},
            )
        )
        if len(self._timings[name]) > 10000:
            self._timings[name] = self._timings[name][-5000:]

    def get_snapshot(self) -> dict[str, Any]:
        snapshot: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "counters": dict(self._counters),
            "gauges": dict(self._gauges),
        }
        histograms = {}
        for name, values in self._histograms.items():
            if values:
                sorted_vals = sorted(values)
                n = len(sorted_vals)
                histograms[name] = {
                    "count": n,
                    "min": sorted_vals[0],
                    "max": sorted_vals[-1],
                    "avg": sum(sorted_vals) / n,
                    "p50": sorted_vals[n // 2],
                    "p95": sorted_vals[int(n * 0.95)],
                    "p99": sorted_vals[int(n * 0.99)],
                }
        snapshot["histograms"] = histograms

        timings = {}
        for name, points in self._timings.items():
            if points:
                values = [p.value for p in points]
                sorted_vals = sorted(values)
                n = len(sorted_vals)
                timings[name] = {
                    "count": n,
                    "min": sorted_vals[0],
                    "max": sorted_vals[-1],
                    "avg": sum(sorted_vals) / n,
                    "p50": sorted_vals[n // 2],
                    "p95": sorted_vals[int(n * 0.95)],
                    "p99": sorted_vals[int(n * 0.99)],
                }
        snapshot["timings"] = timings
        return snapshot

    def get_counters(self) -> dict[str, int]:
        return dict(self._counters)


metrics_collector = MetricsCollector()
