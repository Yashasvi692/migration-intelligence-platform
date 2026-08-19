from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Any, cast

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeMetadata,
    KnowledgeSearchIndex,
)
from migration_intelligence.schemas.search_index import (
    SearchResultItem,
    SearchResults,
)

_CONTENT_FIELDS = frozenset({"title", "description", "knowledge_category"})


@dataclass
class IndexResult:
    success: bool
    knowledge_item_id: uuid.UUID
    message: str


async def incremental_update(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
    changed_fields: set[str] | None = None,
) -> IndexResult:
    if changed_fields is None or (changed_fields & _CONTENT_FIELDS):
        return await index_item(session, knowledge_item_id)

    existing = await _get_index_record(session, knowledge_item_id)
    if existing is None:
        return await index_item(session, knowledge_item_id)

    item = await session.get(KnowledgeItem, knowledge_item_id)
    if item is None:
        return IndexResult(
            success=False,
            knowledge_item_id=knowledge_item_id,
            message="Knowledge item not found.",
        )

    if "lifecycle_stage" in changed_fields:
        existing.lifecycle_stage = (
            item.lifecycle_stage.value if item.lifecycle_stage else ""
        )
    if "validation_status" in changed_fields:
        existing.validation_status = (
            item.validation_status.value if item.validation_status else ""
        )

    await session.commit()
    return IndexResult(
        success=True,
        knowledge_item_id=knowledge_item_id,
        message=f"Incrementally updated index for '{item.title}'.",
    )


async def index_item(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> IndexResult:
    item = await session.get(KnowledgeItem, knowledge_item_id)
    if item is None:
        return IndexResult(
            success=False,
            knowledge_item_id=knowledge_item_id,
            message="Knowledge item not found.",
        )

    meta = await _get_metadata(session, knowledge_item_id)
    tags = _parse_json_list(meta.tags) if meta else []
    labels = _parse_json_dict(meta.labels) if meta else {}

    content_parts = [item.title or ""]
    if item.description:
        content_parts.append(item.description)
    content_parts.append(
        item.knowledge_category.value if item.knowledge_category else ""
    )
    content_parts.extend(tags)
    content_parts.extend(f"{k} {v}" for k, v in labels.items())
    content_text = " ".join(content_parts).lower()

    tags_text = " ".join(tags).lower() if tags else None
    labels_text = (
        " ".join(f"{k} {v}" for k, v in labels.items()).lower() if labels else None
    )

    existing = await _get_index_record(session, knowledge_item_id)
    if existing is not None:
        existing.content_text = content_text
        existing.title = item.title
        existing.description = item.description
        existing.category = (
            item.knowledge_category.value if item.knowledge_category else ""
        )
        existing.lifecycle_stage = (
            item.lifecycle_stage.value if item.lifecycle_stage else ""
        )
        existing.validation_status = (
            item.validation_status.value if item.validation_status else ""
        )
        existing.tags_text = tags_text
        existing.labels_text = labels_text
    else:
        entry = KnowledgeSearchIndex(
            knowledge_item_id=knowledge_item_id,
            content_text=content_text,
            title=item.title,
            description=item.description,
            category=(item.knowledge_category.value if item.knowledge_category else ""),
            lifecycle_stage=(
                item.lifecycle_stage.value if item.lifecycle_stage else ""
            ),
            validation_status=(
                item.validation_status.value if item.validation_status else ""
            ),
            tags_text=tags_text,
            labels_text=labels_text,
        )
        session.add(entry)

    await session.commit()
    return IndexResult(
        success=True,
        knowledge_item_id=knowledge_item_id,
        message=f"Indexed knowledge item '{item.title}'.",
    )


async def reindex_all(session: AsyncSession) -> int:
    stmt = select(KnowledgeItem)
    result = await session.execute(stmt)
    items = list(result.scalars().all())
    count = 0
    for item in items:
        idx_result = await index_item(session, item.id)
        if idx_result.success:
            count += 1
    return count


async def search(
    session: AsyncSession,
    query: str,
    *,
    category: str | None = None,
    lifecycle_stage: str | None = None,
    validation_status: str | None = None,
    offset: int = 0,
    limit: int = 100,
) -> SearchResults:
    if not query:
        base = select(KnowledgeSearchIndex)
        count_base = select(func.count()).select_from(KnowledgeSearchIndex)
    else:
        terms = query.lower().split()
        filters = [KnowledgeSearchIndex.content_text.contains(t) for t in terms]
        title_match = [KnowledgeSearchIndex.title.ilike(f"%{t}%") for t in terms]
        base = select(KnowledgeSearchIndex).where(or_(*filters, *title_match))
        count_base = (
            select(func.count())
            .select_from(KnowledgeSearchIndex)
            .where(or_(*filters, *title_match))
        )

    if category:
        base = base.where(KnowledgeSearchIndex.category == category)
        count_base = count_base.where(KnowledgeSearchIndex.category == category)
    if lifecycle_stage:
        base = base.where(KnowledgeSearchIndex.lifecycle_stage == lifecycle_stage)
        count_base = count_base.where(
            KnowledgeSearchIndex.lifecycle_stage == lifecycle_stage
        )
    if validation_status:
        base = base.where(KnowledgeSearchIndex.validation_status == validation_status)
        count_base = count_base.where(
            KnowledgeSearchIndex.validation_status == validation_status
        )

    count_result = await session.execute(count_base)
    total = count_result.scalar()
    if total is None:
        total = 0

    base = base.order_by(KnowledgeSearchIndex.title.asc())
    result = await session.execute(base.offset(offset).limit(limit))
    entries = list(result.scalars().all())

    items = [
        SearchResultItem(
            knowledge_item_id=e.knowledge_item_id,
            title=e.title,
            category=e.category,
            lifecycle_stage=e.lifecycle_stage,
            validation_status=e.validation_status,
            score=_compute_score(query, e),
        )
        for e in entries
    ]

    items.sort(key=lambda x: x.score, reverse=True)

    return SearchResults(
        query=query,
        results=items,
        total=total,
        offset=offset,
        limit=limit,
    )


def _compute_score(query: str, entry: KnowledgeSearchIndex) -> float:
    if not query:
        return 0.0
    q = query.lower()
    score = 0.0
    if entry.title.lower() == q:
        score += 10.0
    elif entry.title.lower().startswith(q):
        score += 5.0
    elif q in entry.title.lower():
        score += 3.0

    if entry.content_text:
        term_count = entry.content_text.count(q)
        score += term_count * 0.5

    if entry.tags_text and q in entry.tags_text:
        score += 2.0
    if entry.labels_text and q in entry.labels_text:
        score += 1.0

    return score


async def _get_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeMetadata | None:
    stmt = select(KnowledgeMetadata).where(
        KnowledgeMetadata.knowledge_item_id == knowledge_item_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def _get_index_record(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeSearchIndex | None:
    stmt = select(KnowledgeSearchIndex).where(
        KnowledgeSearchIndex.knowledge_item_id == knowledge_item_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


def _parse_json_list(value: str | None) -> list[Any]:
    if not value:
        return []
    try:
        return cast(list[Any], json.loads(value))
    except (json.JSONDecodeError, TypeError):
        return [v.strip() for v in value.split(",")]


def _parse_json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    return cast(dict[str, Any], json.loads(value))
