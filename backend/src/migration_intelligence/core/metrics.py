from collections import defaultdict
from typing import Any

_request_counts: defaultdict[str, int] = defaultdict(int)
_error_counts: defaultdict[str, int] = defaultdict(int)
_latency_buckets: defaultdict[str, list[float]] = defaultdict(list)
_active_requests: int = 0


def record_request(method: str, path: str, status: int, duration: float) -> None:
    _request_counts[f"{method} {path}"] += 1
    if status >= 400:
        _error_counts[f"{method} {path}"] += 1
    _latency_buckets[path].append(duration)


def get_metrics() -> dict[str, Any]:
    avg_latency: dict[str, float] = {}
    for path, latencies in _latency_buckets.items():
        if latencies:
            avg_latency[path] = round(sum(latencies) / len(latencies), 4)
    return {
        "total_requests": dict(_request_counts),
        "errors": dict(_error_counts),
        "avg_latency_ms": avg_latency,
        "active_requests": _active_requests,
    }


def reset_metrics() -> None:
    _request_counts.clear()
    _error_counts.clear()
    _latency_buckets.clear()
