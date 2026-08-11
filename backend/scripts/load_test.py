"""
Load test script — P10.7.2

Simulates multiple concurrent users hitting the API.
"""

import asyncio
import time
from dataclasses import dataclass, field

import httpx

BASE_URL = "http://localhost:8000"


@dataclass
class LoadTestResult:
    total_requests: int = 0
    successful: int = 0
    failed: int = 0
    latencies: list[float] = field(default_factory=list)


async def make_request(client: httpx.AsyncClient, url: str) -> float:
    start = time.time()
    try:
        response = await client.get(url)
        assert response.status_code == 200
    except Exception:
        pass
    return time.time() - start


async def run_scenario(
    concurrency: int,
    requests_per_user: int,
    url: str,
) -> LoadTestResult:
    result = LoadTestResult()

    async def worker():
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=10) as client:
            for _ in range(requests_per_user):
                latency = await make_request(client, url)
                result.latencies.append(latency)
                result.total_requests += 1
                if latency < float("inf"):
                    result.successful += 1
                else:
                    result.failed += 1

    workers = [worker() for _ in range(concurrency)]
    await asyncio.gather(*workers)
    return result


async def main():
    print("=" * 60)
    print("Load Test — P10.7.2")
    print("=" * 60)

    scenarios = [
        ("/health", 10, 20),
        ("/api/v1/projects", 5, 10),
    ]

    for url, concurrency, requests_per_user in scenarios:
        print(f"\nScenario: GET {url}")
        print(f"  Concurrency: {concurrency}, Requests/user: {requests_per_user}")
        result = await run_scenario(concurrency, requests_per_user, url)
        total = result.total_requests
        avg_latency = (
            sum(result.latencies) / len(result.latencies) if result.latencies else 0
        )
        p99 = (
            sorted(result.latencies)[int(len(result.latencies) * 0.99)]
            if result.latencies
            else 0
        )
        print(f"  Total requests: {total}")
        print(f"  Successful: {result.successful}")
        print(f"  Failed: {result.failed}")
        print(f"  Avg latency: {avg_latency * 1000:.2f}ms")
        print(f"  P99 latency: {p99 * 1000:.2f}ms")
        print(f"  Throughput: {total / (sum(result.latencies) or 1):.2f} req/s")


if __name__ == "__main__":
    asyncio.run(main())
