from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.evidence import EvidenceRecord
from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeMetadata,
    KnowledgeRelationship,
)
from migration_intelligence.schemas.query import (
    KnowledgeQueryParams,
    QueryResult,
    QueryResultItem,
)
from migration_intelligence.services.search_index import search as search_index


async def query_knowledge(
    session: AsyncSession,
    params: KnowledgeQueryParams,
) -> QueryResult:
    base = select(KnowledgeItem)
    count_base = select(func.count()).select_from(KnowledgeItem)

    if params.knowledge_category:
        base = base.where(
            KnowledgeItem.knowledge_category.in_(params.knowledge_category)
        )
        count_base = count_base.where(
            KnowledgeItem.knowledge_category.in_(params.knowledge_category)
        )
    if params.lifecycle_stage:
        base = base.where(KnowledgeItem.lifecycle_stage.in_(params.lifecycle_stage))
        count_base = count_base.where(
            KnowledgeItem.lifecycle_stage.in_(params.lifecycle_stage)
        )
    if params.validation_status:
        base = base.where(KnowledgeItem.validation_status.in_(params.validation_status))
        count_base = count_base.where(
            KnowledgeItem.validation_status.in_(params.validation_status)
        )
    if params.confidence_min is not None:
        base = base.where(KnowledgeItem.confidence_score >= params.confidence_min)
        count_base = count_base.where(
            KnowledgeItem.confidence_score >= params.confidence_min
        )
    if params.confidence_max is not None:
        base = base.where(KnowledgeItem.confidence_score <= params.confidence_max)
        count_base = count_base.where(
            KnowledgeItem.confidence_score <= params.confidence_max
        )
    if params.version:
        base = base.where(KnowledgeItem.version == params.version)
        count_base = count_base.where(KnowledgeItem.version == params.version)
    if params.deprecation_status:
        base = base.where(KnowledgeItem.deprecation_status == params.deprecation_status)
        count_base = count_base.where(
            KnowledgeItem.deprecation_status == params.deprecation_status
        )

    if any(
        [
            params.tags,
            params.labels,
            params.authoring_source,
            params.owner,
            params.applicable_technologies,
            params.applicable_domains,
        ]
    ):
        base = base.join(KnowledgeMetadata)
        count_base = count_base.join(KnowledgeMetadata)
        if params.tags:
            base = base.where(KnowledgeMetadata.tags.ilike(f"%{params.tags}%"))
            count_base = count_base.where(
                KnowledgeMetadata.tags.ilike(f"%{params.tags}%")
            )
        if params.labels:
            base = base.where(KnowledgeMetadata.labels.ilike(f"%{params.labels}%"))
            count_base = count_base.where(
                KnowledgeMetadata.labels.ilike(f"%{params.labels}%")
            )
        if params.authoring_source:
            base = base.where(
                KnowledgeMetadata.authoring_source == params.authoring_source
            )
            count_base = count_base.where(
                KnowledgeMetadata.authoring_source == params.authoring_source
            )
        if params.owner:
            base = base.where(KnowledgeMetadata.owner == params.owner)
            count_base = count_base.where(KnowledgeMetadata.owner == params.owner)
        if params.applicable_technologies:
            base = base.where(
                KnowledgeMetadata.applicable_technologies.ilike(
                    f"%{params.applicable_technologies}%"
                )
            )
            count_base = count_base.where(
                KnowledgeMetadata.applicable_technologies.ilike(
                    f"%{params.applicable_technologies}%"
                )
            )
        if params.applicable_domains:
            base = base.where(
                KnowledgeMetadata.applicable_migration_domains.ilike(
                    f"%{params.applicable_domains}%"
                )
            )
            count_base = count_base.where(
                KnowledgeMetadata.applicable_migration_domains.ilike(
                    f"%{params.applicable_domains}%"
                )
            )

    if params.related_to_item_id:
        subq = (
            select(KnowledgeRelationship.source_knowledge_item_id).where(
                KnowledgeRelationship.target_knowledge_item_id
                == params.related_to_item_id
            )
        ).union(
            select(KnowledgeRelationship.target_knowledge_item_id).where(
                KnowledgeRelationship.source_knowledge_item_id
                == params.related_to_item_id
            )
        )
        base = base.where(KnowledgeItem.id.in_(subq))
        count_base = count_base.where(KnowledgeItem.id.in_(subq))

    count_result = await session.execute(count_base)
    total = count_result.scalar() or 0

    base = base.order_by(KnowledgeItem.created_at.desc())
    result = await session.execute(base.offset(params.offset).limit(params.limit))
    items = list(result.scalars().all())

    enriched = []
    for item in items:
        meta = None
        if any(
            [
                params.tags,
                params.labels,
                params.authoring_source,
                params.owner,
                params.applicable_technologies,
                params.applicable_domains,
            ]
        ):
            meta = await _get_metadata(session, item.id)
        evidence_count = await _count_evidence(session, item.id)
        rel_count = await _count_relationships(session, item.id)
        enriched.append(_to_result_item(item, meta, evidence_count, rel_count))

    return QueryResult(
        items=enriched,
        total=total,
        offset=params.offset,
        limit=params.limit,
    )


async def search_knowledge(
    session: AsyncSession,
    query_text: str,
    *,
    category: str | None = None,
    lifecycle_stage: str | None = None,
    validation_status: str | None = None,
    offset: int = 0,
    limit: int = 100,
) -> QueryResult:
    sr = await search_index(
        session,
        query_text,
        category=category,
        lifecycle_stage=lifecycle_stage,
        validation_status=validation_status,
        offset=offset,
        limit=limit,
    )
    item_ids = [r.knowledge_item_id for r in sr.results]
    if not item_ids:
        return QueryResult(items=[], total=0, offset=offset, limit=limit)

    stmt = select(KnowledgeItem).where(KnowledgeItem.id.in_(item_ids))
    result = await session.execute(stmt)
    items_map = {item.id: item for item in result.scalars().all()}

    query_items = []
    for r in sr.results:
        item = items_map.get(r.knowledge_item_id)
        if item is not None:
            meta = await _get_metadata(session, item.id)
            evidence_count = await _count_evidence(session, item.id)
            rel_count = await _count_relationships(session, item.id)
            query_items.append(_to_result_item(item, meta, evidence_count, rel_count))

    return QueryResult(
        items=query_items,
        total=sr.total,
        offset=offset,
        limit=limit,
    )


def _to_result_item(
    item: KnowledgeItem,
    meta: KnowledgeMetadata | None = None,
    evidence_count: int = 0,
    relationship_count: int = 0,
) -> QueryResultItem:
    return QueryResultItem(
        id=item.id,
        title=item.title,
        knowledge_category=item.knowledge_category,
        description=item.description,
        confidence_score=item.confidence_score,
        validation_status=item.validation_status,
        lifecycle_stage=item.lifecycle_stage,
        version=item.version,
        publication_date=item.publication_date,
        deprecation_status=item.deprecation_status,
        created_at=item.created_at,
        updated_at=item.updated_at,
        tags=meta.tags if meta else None,
        labels=meta.labels if meta else None,
        authoring_source=meta.authoring_source if meta else None,
        owner=meta.owner if meta else None,
        applicable_technologies=meta.applicable_technologies if meta else None,
        applicable_domains=meta.applicable_migration_domains if meta else None,
        evidence_count=evidence_count,
        relationship_count=relationship_count,
    )


async def _get_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeMetadata | None:
    stmt = select(KnowledgeMetadata).where(
        KnowledgeMetadata.knowledge_item_id == knowledge_item_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def _count_evidence(session: AsyncSession, knowledge_item_id: uuid.UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(EvidenceRecord)
        .where(EvidenceRecord.knowledge_item_id == knowledge_item_id)
    )
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _count_relationships(
    session: AsyncSession, knowledge_item_id: uuid.UUID
) -> int:
    stmt = (
        select(func.count())
        .select_from(KnowledgeRelationship)
        .where(
            (KnowledgeRelationship.source_knowledge_item_id == knowledge_item_id)
            | (KnowledgeRelationship.target_knowledge_item_id == knowledge_item_id)
        )
    )
    result = await session.execute(stmt)
    return result.scalar() or 0
