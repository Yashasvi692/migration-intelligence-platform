from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.schemas.common import (
    ErrorDetail,
    ListResponse,
    StandardResponse,
)
from migration_intelligence.services.auth import User, get_current_user
from migration_intelligence.services.job_queue import Job, JobPriority, JobQueue
from migration_intelligence.services.workflow_engine import (
    WorkflowEngine,
    WorkflowInstance,
    WorkflowStep,
)
from migration_intelligence.services.workflow_recovery import (
    RecoveryConfig,
    WorkflowRecovery,
)

router = APIRouter(prefix="/api/v1/workflows", tags=["Workflows"])

_engine = WorkflowEngine()
_queue = JobQueue()
_recovery = WorkflowRecovery()


# Job endpoints — must be before /{workflow_id} to avoid path param shadowing


@router.post(
    "/jobs",
    response_model=StandardResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def create_job(
    name: str,
    priority: JobPriority = JobPriority.MEDIUM,
    metadata: dict[str, Any] | None = None,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    job = _queue.enqueue(name, _noop_handler, priority, metadata)
    return StandardResponse[dict[str, Any]](
        data=_serialize_job(job),
    )


@router.get(
    "/jobs/{job_id}",
    response_model=StandardResponse[dict[str, Any]],
)
async def get_job(
    job_id: str,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    job = _queue.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(code="NOT_FOUND", message="Job not found").model_dump(),
        )
    return StandardResponse[dict[str, Any]](
        data=_serialize_job(job),
    )


@router.post(
    "/jobs/{job_id}/cancel",
    response_model=StandardResponse[dict[str, Any]],
)
async def cancel_job(
    job_id: str,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    cancelled = _queue.cancel_job(job_id)
    if not cancelled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="CANCEL_FAILED",
                message="Job cannot be cancelled",
            ).model_dump(),
        )
    job = _queue.get_job(job_id)
    return StandardResponse[dict[str, Any]](
        data=_serialize_job(job) if job else None,
    )


@router.get(
    "/jobs",
    response_model=StandardResponse[ListResponse[dict[str, Any]]],
)
async def list_jobs(
    status_filter: str | None = Query(None, alias="status"),
    limit: int = Query(100, ge=1, le=500),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    from migration_intelligence.services.job_queue import JobStatus

    sf = JobStatus(status_filter) if status_filter else None
    jobs = _queue.list_jobs(sf, limit)
    items = [_serialize_job(j) for j in jobs]
    return StandardResponse[ListResponse[dict[str, Any]]](
        data=ListResponse[dict[str, Any]](
            items=items,
            total=len(items),
        ),
    )


# Recovery endpoints — must be before /{workflow_id}


@router.get(
    "/recovery/config",
    response_model=RecoveryConfig,
)
async def get_recovery_config(
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    return RecoveryConfig()


# Workflow instance endpoints


@router.post(
    "",
    response_model=StandardResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def create_workflow(
    name: str,
    steps: list[dict[str, Any]],
    context: dict[str, Any] | None = None,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    workflow_steps = [
        WorkflowStep(
            name=s["name"],
            handler=_noop_handler,
            dependencies=s.get("dependencies", []),
        )
        for s in steps
    ]
    instance = _engine.create_workflow(name, workflow_steps, context)
    return StandardResponse[dict[str, Any]](
        data={
            "id": instance.id,
            "name": instance.name,
            "status": instance.status.value,
            "steps": len(instance.steps),
        },
    )


@router.get(
    "",
    response_model=StandardResponse[ListResponse[dict[str, Any]]],
)
async def list_workflows(
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    instances = _engine.list_workflows()
    items = [_serialize_workflow(w) for w in instances]
    return StandardResponse[ListResponse[dict[str, Any]]](
        data=ListResponse[dict[str, Any]](
            items=items,
            total=len(items),
        ),
    )


@router.get(
    "/{workflow_id}",
    response_model=StandardResponse[dict[str, Any]],
)
async def get_workflow(
    workflow_id: str,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    instance = _engine.get_workflow(workflow_id)
    if instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Workflow not found"
            ).model_dump(),
        )
    return StandardResponse[dict[str, Any]](
        data=_serialize_workflow(instance),
    )


@router.post(
    "/{workflow_id}/execute",
    response_model=StandardResponse[dict[str, Any]],
)
async def execute_workflow(
    workflow_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    instance = await _engine.execute(workflow_id, db)
    return StandardResponse[dict[str, Any]](
        data=_serialize_workflow(instance),
    )


@router.post(
    "/{workflow_id}/cancel",
    response_model=StandardResponse[dict[str, Any]],
)
async def cancel_workflow(
    workflow_id: str,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    cancelled = _engine.cancel_workflow(workflow_id)
    if not cancelled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="CANCEL_FAILED",
                message="Workflow cannot be cancelled",
            ).model_dump(),
        )
    instance = _engine.get_workflow(workflow_id)
    return StandardResponse[dict[str, Any]](
        data=_serialize_workflow(instance) if instance else None,
    )


def _serialize_workflow(w: WorkflowInstance) -> dict[str, Any]:
    return {
        "id": w.id,
        "name": w.name,
        "status": w.status.value,
        "steps": {
            name: {
                "name": s.name,
                "status": s.status.value,
                "error": s.error,
                "dependencies": s.dependencies,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            }
            for name, s in w.steps.items()
        },
        "created_at": w.created_at.isoformat(),
        "updated_at": w.updated_at.isoformat(),
        "error": w.error,
    }


def _serialize_job(j: Job) -> dict[str, Any]:
    return {
        "id": j.id,
        "name": j.name,
        "status": j.status.value,
        "priority": j.priority.value,
        "progress": j.progress,
        "progress_message": j.progress_message,
        "error": j.error,
        "created_at": j.created_at.isoformat(),
        "started_at": j.started_at.isoformat() if j.started_at else None,
        "completed_at": j.completed_at.isoformat() if j.completed_at else None,
    }


async def _noop_handler(**kwargs: Any) -> dict[str, Any]:
    return {"status": "ok"}
