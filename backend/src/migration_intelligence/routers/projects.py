from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.repositories.project import ProjectRepository
from migration_intelligence.schemas.common import (
    ErrorDetail,
    ListResponse,
    PaginationInfo,
    StandardResponse,
)
from migration_intelligence.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from migration_intelligence.services.auth import User, get_current_user

router = APIRouter(prefix="/api/v1/projects", tags=["Projects"])


@router.post(
    "",
    response_model=StandardResponse[ProjectResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    data: ProjectCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectRepository(db)
    project = await repo.create(data)
    return StandardResponse[ProjectResponse](
        data=ProjectResponse.model_validate(project),
    )


@router.get(
    "/{project_id}",
    response_model=StandardResponse[ProjectResponse],
)
async def get_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectRepository(db)
    project = await repo.get(project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Project not found"
            ).model_dump(),
        )
    return StandardResponse[ProjectResponse](
        data=ProjectResponse.model_validate(project),
    )


@router.patch(
    "/{project_id}",
    response_model=StandardResponse[ProjectResponse],
)
async def update_project(
    project_id: uuid.UUID,
    data: ProjectUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectRepository(db)
    project = await repo.update(project_id, data)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Project not found"
            ).model_dump(),
        )
    return StandardResponse[ProjectResponse](
        data=ProjectResponse.model_validate(project),
    )


@router.delete(
    "/{project_id}",
    response_model=StandardResponse[None],
)
async def delete_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectRepository(db)
    deleted = await repo.delete(project_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Project not found"
            ).model_dump(),
        )
    return StandardResponse[None]()


@router.get(
    "",
    response_model=StandardResponse[ListResponse[ProjectResponse]],
)
async def list_projects(
    db: Annotated[AsyncSession, Depends(get_db)],
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    status_filter: str | None = Query(None, alias="status"),
    search: str | None = Query(None),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ProjectRepository(db)
    filters: dict = {}
    if status_filter:
        filters["status"] = status_filter
    if search:
        filters["name"] = search
    projects, total = await repo.search(
        filters=filters if filters else None,
        offset=offset,
        limit=limit,
    )
    items = [ProjectResponse.model_validate(p) for p in projects]
    return StandardResponse[ListResponse[ProjectResponse]](
        data=ListResponse[ProjectResponse](
            items=items,
            total=total,
            offset=offset,
            limit=limit,
        ),
        pagination=PaginationInfo(offset=offset, limit=limit, total=total),
    )
