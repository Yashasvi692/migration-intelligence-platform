from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.repositories.project_config import (
    ProjectConfigurationRepository,
)
from migration_intelligence.schemas.common import (
    ErrorDetail,
    StandardResponse,
)
from migration_intelligence.schemas.project_config import (
    ProjectConfigurationCreate,
    ProjectConfigurationResponse,
    ProjectConfigurationUpdate,
)
from migration_intelligence.services.auth import User, get_current_user

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/config", tags=["Project Configuration"]
)


@router.put(
    "",
    response_model=StandardResponse[ProjectConfigurationResponse],
)
async def upsert_project_config(
    project_id: uuid.UUID,
    data: ProjectConfigurationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectConfigurationRepository(db)
    existing = await repo.get_by_project(project_id)
    if existing:
        config = await repo.update(
            project_id, ProjectConfigurationUpdate(**data.model_dump())
        )
    else:
        config = await repo.create(project_id, data)
    return StandardResponse[ProjectConfigurationResponse](
        data=ProjectConfigurationResponse.model_validate(config),
    )


@router.get(
    "",
    response_model=StandardResponse[ProjectConfigurationResponse],
)
async def get_project_config(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectConfigurationRepository(db)
    config = await repo.get_by_project(project_id)
    if config is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Configuration not found"
            ).model_dump(),
        )
    return StandardResponse[ProjectConfigurationResponse](
        data=ProjectConfigurationResponse.model_validate(config),
    )


@router.patch(
    "",
    response_model=StandardResponse[ProjectConfigurationResponse],
)
async def update_project_config(
    project_id: uuid.UUID,
    data: ProjectConfigurationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectConfigurationRepository(db)
    config = await repo.update(project_id, data)
    if config is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Configuration not found"
            ).model_dump(),
        )
    return StandardResponse[ProjectConfigurationResponse](
        data=ProjectConfigurationResponse.model_validate(config),
    )


@router.delete(
    "",
    response_model=StandardResponse[None],
)
async def delete_project_config(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectConfigurationRepository(db)
    deleted = await repo.delete(project_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Configuration not found"
            ).model_dump(),
        )
    return StandardResponse[None]()
