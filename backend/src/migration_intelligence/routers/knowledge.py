from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.schemas.common import (
    ErrorDetail,
    ListResponse,
    PaginationInfo,
    StandardResponse,
)
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemResponse,
    KnowledgeItemUpdate,
    KnowledgeVersionResponse,
)
from migration_intelligence.schemas.recommendation import RecommendationResult
from migration_intelligence.services.auth import User, get_current_user
from migration_intelligence.services.knowledge import (
    create_knowledge_item,
    get_knowledge_version_history,
    publish_knowledge_item,
    transition_lifecycle_stage,
)
from migration_intelligence.services.recommender import recommend_related

router = APIRouter(prefix="/api/v1/projects/{project_id}/knowledge", tags=["Knowledge"])


@router.post(
    "",
    response_model=StandardResponse[KnowledgeItemResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_knowledge(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    title: str = Query(..., min_length=1),
    category: str = Query(..., alias="category"),
    description: str | None = Query(None),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    from migration_intelligence.models.knowledge import KnowledgeCategory

    try:
        knowledge_category = KnowledgeCategory(category)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="INVALID_CATEGORY",
                message=f"Invalid category '{category}'",
            ).model_dump(),
        )

    repo = KnowledgeRepository(session=db)
    result = await create_knowledge_item(
        repo=repo,
        title=title,
        knowledge_category=knowledge_category,
        description=description,
    )
    if not result.success or result.item is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorDetail(
                code="CREATE_FAILED", message=result.message
            ).model_dump(),
        )
    return StandardResponse[KnowledgeItemResponse](
        data=KnowledgeItemResponse.model_validate(result.item),
    )


@router.get(
    "",
    response_model=StandardResponse[ListResponse[KnowledgeItemResponse]],
)
async def list_knowledge(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    category: str | None = Query(None),
    search: str | None = Query(None),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = KnowledgeRepository(session=db)
    filters: dict = {}
    if category:
        from migration_intelligence.models.knowledge import KnowledgeCategory

        try:
            filters["knowledge_category"] = KnowledgeCategory(category)
        except ValueError:
            pass
    if search:
        filters["title"] = search
    items, total = await repo.search(
        filters=filters if filters else None, offset=offset, limit=limit
    )
    return StandardResponse[ListResponse[KnowledgeItemResponse]](
        data=ListResponse(
            items=[KnowledgeItemResponse.model_validate(i) for i in items],
            total=total,
            offset=offset,
            limit=limit,
        ),
        pagination=PaginationInfo(offset=offset, limit=limit, total=total),
    )


@router.get(
    "/{knowledge_id}",
    response_model=StandardResponse[KnowledgeItemResponse],
)
async def get_knowledge(
    project_id: uuid.UUID,
    knowledge_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = KnowledgeRepository(session=db)
    item = await repo.get(knowledge_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Knowledge item not found"
            ).model_dump(),
        )
    return StandardResponse[KnowledgeItemResponse](
        data=KnowledgeItemResponse.model_validate(item),
    )


@router.patch(
    "/{knowledge_id}",
    response_model=StandardResponse[KnowledgeItemResponse],
)
async def update_knowledge(
    project_id: uuid.UUID,
    knowledge_id: uuid.UUID,
    data: KnowledgeItemUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = KnowledgeRepository(session=db)
    item = await repo.update(knowledge_id, data)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Knowledge item not found"
            ).model_dump(),
        )
    return StandardResponse[KnowledgeItemResponse](
        data=KnowledgeItemResponse.model_validate(item),
    )


@router.delete(
    "/{knowledge_id}",
    response_model=StandardResponse[None],
)
async def delete_knowledge(
    project_id: uuid.UUID,
    knowledge_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = KnowledgeRepository(session=db)
    deleted = await repo.delete(knowledge_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Knowledge item not found"
            ).model_dump(),
        )
    return StandardResponse[None]()


@router.post(
    "/{knowledge_id}/publish",
    response_model=StandardResponse[KnowledgeItemResponse],
)
async def publish_knowledge(
    project_id: uuid.UUID,
    knowledge_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = KnowledgeRepository(session=db)
    result = await publish_knowledge_item(repo, knowledge_id)
    if not result.success or result.item is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="PUBLISH_FAILED", message=result.message
            ).model_dump(),
        )
    return StandardResponse[KnowledgeItemResponse](
        data=KnowledgeItemResponse.model_validate(result.item),
    )


@router.get(
    "/{knowledge_id}/versions",
    response_model=StandardResponse[ListResponse[KnowledgeVersionResponse]],
)
async def list_knowledge_versions(
    project_id: uuid.UUID,
    knowledge_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = KnowledgeRepository(session=db)
    versions = await get_knowledge_version_history(repo, knowledge_id)
    return StandardResponse[ListResponse[KnowledgeVersionResponse]](
        data=ListResponse(items=versions, total=len(versions)),
    )


@router.get(
    "/{knowledge_id}/related",
    response_model=StandardResponse[RecommendationResult],
)
async def get_related_knowledge(
    project_id: uuid.UUID,
    knowledge_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    max_results: int = Query(10, ge=1, le=50),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    result = await recommend_related(db, knowledge_id, max_results=max_results)
    return StandardResponse[RecommendationResult](data=result)


@router.post(
    "/{knowledge_id}/transition",
    response_model=StandardResponse[KnowledgeItemResponse],
)
async def transition_knowledge_stage(
    project_id: uuid.UUID,
    knowledge_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    target_stage: str = Query(...),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    from migration_intelligence.models.knowledge import LifecycleStage

    try:
        stage = LifecycleStage(target_stage)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="INVALID_STAGE",
                message=f"Invalid lifecycle stage '{target_stage}'",
            ).model_dump(),
        )

    repo = KnowledgeRepository(session=db)
    result = await transition_lifecycle_stage(repo, knowledge_id, stage)
    if not result.success or result.item is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="TRANSITION_FAILED", message=result.message
            ).model_dump(),
        )
    return StandardResponse[KnowledgeItemResponse](
        data=KnowledgeItemResponse.model_validate(result.item),
    )
