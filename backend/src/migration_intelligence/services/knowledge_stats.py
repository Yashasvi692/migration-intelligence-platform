from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    LifecycleStage,
)
from migration_intelligence.schemas.stats import (
    CategoryCount,
    KnowledgeStatistics,
    LifecycleStageCount,
    ValidationStatusCount,
)
from migration_intelligence.services.knowledge import ACTIVE_STAGES


async def get_knowledge_statistics(
    session: AsyncSession,
) -> KnowledgeStatistics:
    total = await _count(session, select(func.count()).select_from(KnowledgeItem))

    published = await _count(
        session,
        select(func.count())
        .select_from(KnowledgeItem)
        .where(KnowledgeItem.lifecycle_stage == LifecycleStage.PUBLISHED),
    )

    active = await _count(
        session,
        select(func.count())
        .select_from(KnowledgeItem)
        .where(KnowledgeItem.lifecycle_stage.in_(list(ACTIVE_STAGES))),
    )

    archived = await _count(
        session,
        select(func.count())
        .select_from(KnowledgeItem)
        .where(KnowledgeItem.lifecycle_stage == LifecycleStage.ARCHIVED),
    )

    deleted = await _count(
        session,
        select(func.count())
        .select_from(KnowledgeItem)
        .where(KnowledgeItem.lifecycle_stage == LifecycleStage.DELETED),
    )

    by_category = await _group_by_category(session)
    by_lifecycle = await _group_by_lifecycle(session)
    by_validation = await _group_by_validation(session)

    return KnowledgeStatistics(
        total_items=total,
        total_published=published,
        total_active=active,
        total_archived=archived,
        total_deleted=deleted,
        by_category=by_category,
        by_lifecycle_stage=by_lifecycle,
        by_validation_status=by_validation,
    )


async def _count(session: AsyncSession, stmt) -> int:
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _group_by_category(session: AsyncSession) -> list[CategoryCount]:
    stmt = select(KnowledgeItem.knowledge_category, func.count()).group_by(
        KnowledgeItem.knowledge_category
    )
    result = await session.execute(stmt)
    return [CategoryCount(category=_enum_val(row[0]), count=row[1]) for row in result]


async def _group_by_lifecycle(session: AsyncSession) -> list[LifecycleStageCount]:
    stmt = select(KnowledgeItem.lifecycle_stage, func.count()).group_by(
        KnowledgeItem.lifecycle_stage
    )
    result = await session.execute(stmt)
    return [
        LifecycleStageCount(lifecycle_stage=_enum_val(row[0]), count=row[1])
        for row in result
    ]


async def _group_by_validation(session: AsyncSession) -> list[ValidationStatusCount]:
    stmt = select(KnowledgeItem.validation_status, func.count()).group_by(
        KnowledgeItem.validation_status
    )
    result = await session.execute(stmt)
    return [
        ValidationStatusCount(validation_status=_enum_val(row[0]), count=row[1])
        for row in result
    ]


def _enum_val(val) -> str:
    if hasattr(val, "value"):
        return str(val.value)
    return str(val).lower()
