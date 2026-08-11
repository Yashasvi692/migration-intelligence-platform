from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    @property
    def rank(self) -> int:
        return {"low": 0, "medium": 1, "high": 2, "critical": 3}[self.value]


@dataclass
class Job:
    id: str
    name: str
    handler: Callable[..., Coroutine[Any, Any, Any]]
    status: JobStatus
    priority: JobPriority
    progress: float
    progress_message: str
    created_at: datetime
    result: Any = None
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class JobQueue:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._queue: list[str] = []

    def enqueue(
        self,
        name: str,
        handler: Callable[..., Coroutine[Any, Any, Any]],
        priority: JobPriority = JobPriority.MEDIUM,
        metadata: dict[str, Any] | None = None,
    ) -> Job:
        job = Job(
            id=uuid.uuid4().hex,
            name=name,
            handler=handler,
            status=JobStatus.PENDING,
            priority=priority,
            progress=0.0,
            progress_message="Pending",
            created_at=datetime.now(timezone.utc),
            metadata=metadata or {},
        )
        self._jobs[job.id] = job
        self._queue.append(job.id)
        self._queue.sort(
            key=lambda jid: (
                -self._jobs[jid].priority.rank,
                self._jobs[jid].created_at.timestamp(),
            ),
            reverse=True,
        )
        return job

    async def process_next(self) -> Job | None:
        if not self._queue:
            return None
        job_id = self._queue.pop(0)
        job = self._jobs[job_id]
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(timezone.utc)
        try:
            result = await job.handler(
                update_progress=lambda p, msg: self._update_progress(job_id, p, msg),
            )
            job.result = result
            job.status = JobStatus.COMPLETED
            job.progress = 100.0
            job.progress_message = "Completed"
        except Exception as e:
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.progress_message = f"Failed: {e}"
        finally:
            job.completed_at = datetime.now(timezone.utc)
        return job

    async def process_all(self) -> list[Job]:
        results: list[Job] = []
        while self._queue:
            job = await self.process_next()
            if job:
                results.append(job)
        return results

    def _update_progress(self, job_id: str, progress: float, message: str) -> None:
        job = self._jobs.get(job_id)
        if job:
            job.progress = progress
            job.progress_message = message

    def get_job(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def list_jobs(
        self,
        status_filter: JobStatus | None = None,
        limit: int = 100,
    ) -> list[Job]:
        jobs = list(self._jobs.values())
        if status_filter:
            jobs = [j for j in jobs if j.status == status_filter]
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        return jobs[:limit]

    def cancel_job(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if job is None or job.status in (
            JobStatus.COMPLETED,
            JobStatus.FAILED,
            JobStatus.CANCELLED,
        ):
            return False
        if job.status == JobStatus.PENDING and job_id in self._queue:
            self._queue.remove(job_id)
        job.status = JobStatus.CANCELLED
        job.completed_at = datetime.now(timezone.utc)
        return True
