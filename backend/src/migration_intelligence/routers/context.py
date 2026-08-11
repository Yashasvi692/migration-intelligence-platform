from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.schemas.common import (
    ErrorDetail,
    ListResponse,
    StandardResponse,
)
from migration_intelligence.schemas.context import (
    ContextCreate,
    ContextResponse,
    ContextUpdate,
    ContextVersionResponse,
)
from migration_intelligence.schemas.context_import import (
    ContextImportResult,
    ImportValidationResult,
)
from migration_intelligence.schemas.context_sync import IncrementalSyncResult
from migration_intelligence.services.auth import User, get_current_user
from migration_intelligence.services.context_import import (
    import_context,
    validate_context_for_import,
)
from migration_intelligence.services.context_sync import incremental_sync

router = APIRouter(prefix="/api/v1/projects/{project_id}/context", tags=["Context"])


@router.post(
    "",
    response_model=StandardResponse[ContextResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_context(
    project_id: uuid.UUID,
    data: ContextCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    data.project_id = project_id
    context = await repo.create(data)
    return StandardResponse[ContextResponse](
        data=ContextResponse.model_validate(context),
    )


@router.get(
    "",
    response_model=StandardResponse[ContextResponse],
)
async def get_context(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if not contexts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Context not found for project"
            ).model_dump(),
        )
    return StandardResponse[ContextResponse](
        data=ContextResponse.model_validate(contexts[0]),
    )


@router.put(
    "",
    response_model=StandardResponse[ContextResponse],
)
async def upsert_context(
    project_id: uuid.UUID,
    data: ContextUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if contexts:
        context = await repo.update(contexts[0].id, data)
    else:
        create_data = ContextCreate(
            project_id=project_id, **data.model_dump(exclude_unset=True)
        )
        context = await repo.create(create_data)
    if context is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorDetail(
                code="UPSERT_FAILED", message="Failed to upsert context"
            ).model_dump(),
        )
    return StandardResponse[ContextResponse](
        data=ContextResponse.model_validate(context),
    )


@router.patch(
    "",
    response_model=StandardResponse[ContextResponse],
)
async def update_context(
    project_id: uuid.UUID,
    data: ContextUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if not contexts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Context not found for project"
            ).model_dump(),
        )
    context = await repo.update(contexts[0].id, data)
    return StandardResponse[ContextResponse](
        data=ContextResponse.model_validate(context),
    )


@router.delete(
    "",
    response_model=StandardResponse[None],
)
async def delete_context(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if not contexts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Context not found for project"
            ).model_dump(),
        )
    deleted = await repo.delete(contexts[0].id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorDetail(
                code="DELETE_FAILED", message="Failed to delete context"
            ).model_dump(),
        )
    return StandardResponse[None]()


@router.get(
    "/versions",
    response_model=StandardResponse[ListResponse[ContextVersionResponse]],
)
async def list_context_versions(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if not contexts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Context not found for project"
            ).model_dump(),
        )
    versions = await repo.get_version_history(contexts[0].id)
    items = [ContextVersionResponse.model_validate(v) for v in versions]
    return StandardResponse[ListResponse[ContextVersionResponse]](
        data=ListResponse(items=items, total=len(items)),
    )


@router.post(
    "/import",
    response_model=StandardResponse[ContextImportResult],
)
async def import_context_endpoint(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if not contexts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Context not found for project"
            ).model_dump(),
        )
    result = await import_context(db, contexts[0].id)
    return StandardResponse[ContextImportResult](data=result)


@router.post(
    "/validate",
    response_model=StandardResponse[ImportValidationResult],
)
async def validate_context_endpoint(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if not contexts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Context not found for project"
            ).model_dump(),
        )
    result = await validate_context_for_import(db, contexts[0].id)
    return StandardResponse[ImportValidationResult](data=result)


@router.post(
    "/sync",
    response_model=StandardResponse[IncrementalSyncResult],
)
async def sync_context(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    previous_version: int | None = Query(None, alias="previous_version"),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ContextRepository(db)
    contexts, _ = await repo.search(filters={"project_id": project_id}, limit=1)
    if not contexts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Context not found for project"
            ).model_dump(),
        )
    result = await incremental_sync(
        db, contexts[0].id, previous_version_number=previous_version
    )
    return StandardResponse[IncrementalSyncResult](data=result)
