from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession


class WorkflowStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class WorkflowStep:
    name: str
    handler: Callable[..., Coroutine[Any, Any, Any]]
    dependencies: list[str] = field(default_factory=list)
    status: StepStatus = StepStatus.PENDING
    result: Any = None
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


@dataclass
class WorkflowInstance:
    id: str
    name: str
    status: WorkflowStatus
    steps: dict[str, WorkflowStep]
    context: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    error: str | None = None


class WorkflowEngine:
    def __init__(self) -> None:
        self._instances: dict[str, WorkflowInstance] = {}

    def create_workflow(
        self,
        name: str,
        steps: list[WorkflowStep],
        context: dict[str, Any] | None = None,
    ) -> WorkflowInstance:
        instance = WorkflowInstance(
            id=uuid.uuid4().hex,
            name=name,
            status=WorkflowStatus.PENDING,
            steps={s.name: s for s in steps},
            context=context or {},
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self._instances[instance.id] = instance
        return instance

    async def execute(
        self, instance_id: str, session: AsyncSession | None = None
    ) -> WorkflowInstance:
        instance = self._instances.get(instance_id)
        if instance is None:
            raise ValueError(f"Workflow {instance_id} not found")

        instance.status = WorkflowStatus.RUNNING
        instance.updated_at = datetime.now(timezone.utc)

        completed: set[str] = set()
        for step in instance.steps.values():
            step.status = StepStatus.PENDING

        while len(completed) < len(instance.steps):
            progressed = False
            for step_name, step in instance.steps.items():
                if step.status in (
                    StepStatus.COMPLETED,
                    StepStatus.SKIPPED,
                    StepStatus.FAILED,
                ):
                    continue
                deps_met = all(
                    d in completed or instance.steps[d].status == StepStatus.SKIPPED
                    for d in step.dependencies
                )
                if not deps_met:
                    continue
                progressed = True
                step.status = StepStatus.RUNNING
                step.started_at = datetime.now(timezone.utc)
                try:
                    kwargs: dict[str, Any] = {"context": instance.context}
                    if session is not None:
                        kwargs["session"] = session
                    result = await step.handler(**kwargs)
                    step.result = result
                    step.status = StepStatus.COMPLETED
                    completed.add(step_name)
                    instance.context.update({step_name: result})
                except Exception as e:
                    step.status = StepStatus.FAILED
                    step.error = str(e)
                    instance.status = WorkflowStatus.FAILED
                    instance.error = f"Step '{step_name}' failed: {e}"
                    instance.updated_at = datetime.now(timezone.utc)
                    return instance
                finally:
                    step.completed_at = datetime.now(timezone.utc)
            if not progressed:
                blocked = [
                    s for s in instance.steps.values() if s.status == StepStatus.PENDING
                ]
                instance.status = WorkflowStatus.FAILED
                instance.error = (
                    f"Deadlock detected: {len(blocked)} step(s) cannot proceed"
                )
                instance.updated_at = datetime.now(timezone.utc)
                return instance

        instance.status = WorkflowStatus.COMPLETED
        instance.updated_at = datetime.now(timezone.utc)
        return instance

    def get_workflow(self, instance_id: str) -> WorkflowInstance | None:
        return self._instances.get(instance_id)

    def list_workflows(self) -> list[WorkflowInstance]:
        return list(self._instances.values())

    def cancel_workflow(self, instance_id: str) -> bool:
        instance = self._instances.get(instance_id)
        if instance is None or instance.status in (
            WorkflowStatus.COMPLETED,
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
        ):
            return False
        instance.status = WorkflowStatus.CANCELLED
        instance.updated_at = datetime.now(timezone.utc)
        return True
