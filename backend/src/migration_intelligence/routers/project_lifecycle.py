from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.models.project import ProjectStatus
from migration_intelligence.schemas.common import (
    ErrorDetail,
    StandardResponse,
)
from migration_intelligence.schemas.project import ProjectResponse
from migration_intelligence.services.auth import User, get_current_user
from migration_intelligence.services.lifecycle import (
    LifecycleValidationError,
    ProjectLifecycleService,
)

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/lifecycle", tags=["Project Lifecycle"]
)


@router.post(
    "/transition",
    response_model=StandardResponse[ProjectResponse],
)
async def transition_project(
    project_id: uuid.UUID,
    target_status: ProjectStatus,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    service = ProjectLifecycleService(db)
    try:
        project = await service.transition(project_id, target_status)
    except LifecycleValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(code="INVALID_TRANSITION", message=str(e)).model_dump(),
        )
    return StandardResponse[ProjectResponse](
        data=ProjectResponse.model_validate(project),
    )


@router.post(
    "/archive",
    response_model=StandardResponse[ProjectResponse],
)
async def archive_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    service = ProjectLifecycleService(db)
    try:
        project = await service.archive(project_id)
    except LifecycleValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(code="ARCHIVE_FAILED", message=str(e)).model_dump(),
        )
    return StandardResponse[ProjectResponse](
        data=ProjectResponse.model_validate(project),
    )


@router.get(
    "/history",
    response_model=StandardResponse[list[dict]],
)
async def project_history(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    service = ProjectLifecycleService(db)
    try:
        history = await service.get_history(project_id)
    except LifecycleValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        )
    return StandardResponse[list[dict]](data=history)
