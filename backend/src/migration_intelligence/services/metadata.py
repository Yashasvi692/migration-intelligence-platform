from __future__ import annotations

import json
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeMetadata,
)
from migration_intelligence.schemas.metadata import (
    KnowledgeMetadataResponse,
    LabelSearchResult,
    MetadataCreate,
    MetadataUpdate,
    TagSearchResult,
)


def _to_json(value: list | dict) -> str:
    return json.dumps(value)


def _metadata_to_response(
    meta: KnowledgeMetadata,
) -> KnowledgeMetadataResponse:
    return KnowledgeMetadataResponse.model_validate(meta)


async def set_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
    data: MetadataCreate,
) -> KnowledgeMetadataResponse | None:
    item = await session.get(KnowledgeItem, knowledge_item_id)
    if item is None:
        return None

    existing = await _get_metadata_record(session, knowledge_item_id)
    if existing is not None:
        existing.tags = _to_json(data.tags)
        existing.labels = _to_json(data.labels)
        existing.authoring_source = data.authoring_source
        existing.owner = data.owner
        existing.applicable_technologies = _to_json(data.applicable_technologies)
        existing.applicable_migration_domains = _to_json(
            data.applicable_migration_domains
        )
    else:
        existing = KnowledgeMetadata(
            knowledge_item_id=knowledge_item_id,
            tags=_to_json(data.tags),
            labels=_to_json(data.labels),
            authoring_source=data.authoring_source,
            owner=data.owner,
            applicable_technologies=_to_json(data.applicable_technologies),
            applicable_migration_domains=_to_json(data.applicable_migration_domains),
        )
        session.add(existing)

    await session.commit()
    await session.refresh(existing)
    return _metadata_to_response(existing)


async def update_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
    data: MetadataUpdate,
) -> KnowledgeMetadataResponse | None:
    existing = await _get_metadata_record(session, knowledge_item_id)
    if existing is None:
        return None

    if data.tags is not None:
        existing.tags = _to_json(data.tags)
    if data.labels is not None:
        existing.labels = _to_json(data.labels)
    if data.authoring_source is not None:
        existing.authoring_source = data.authoring_source
    if data.owner is not None:
        existing.owner = data.owner
    if data.applicable_technologies is not None:
        existing.applicable_technologies = _to_json(data.applicable_technologies)
    if data.applicable_migration_domains is not None:
        existing.applicable_migration_domains = _to_json(
            data.applicable_migration_domains
        )

    await session.commit()
    await session.refresh(existing)
    return _metadata_to_response(existing)


async def get_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeMetadataResponse | None:
    meta = await _get_metadata_record(session, knowledge_item_id)
    if meta is None:
        return None
    return _metadata_to_response(meta)


async def _get_metadata_record(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeMetadata | None:
    stmt = select(KnowledgeMetadata).where(
        KnowledgeMetadata.knowledge_item_id == knowledge_item_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def delete_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> bool:
    meta = await _get_metadata_record(session, knowledge_item_id)
    if meta is None:
        return False
    await session.delete(meta)
    await session.commit()
    return True


async def search_by_tag(
    session: AsyncSession,
    tag: str,
) -> TagSearchResult:
    all_meta = await _get_all_metadata(session)
    matching_ids: list[uuid.UUID] = []
    for meta in all_meta:
        tags = _parse_json_list(meta.tags)
        if tag in tags:
            matching_ids.append(meta.knowledge_item_id)
    return TagSearchResult(
        tag=tag,
        knowledge_item_ids=matching_ids,
        count=len(matching_ids),
    )


async def search_by_label(
    session: AsyncSession,
    key: str,
    value: str | None = None,
) -> LabelSearchResult:
    all_meta = await _get_all_metadata(session)
    matching_ids: list[uuid.UUID] = []
    for meta in all_meta:
        labels = _parse_json_dict(meta.labels)
        if value is None:
            if key in labels:
                matching_ids.append(meta.knowledge_item_id)
        elif labels.get(key) == value:
            matching_ids.append(meta.knowledge_item_id)
    return LabelSearchResult(
        key=key,
        value=value or "",
        knowledge_item_ids=matching_ids,
        count=len(matching_ids),
    )


async def _get_all_metadata(
    session: AsyncSession,
) -> list[KnowledgeMetadata]:
    result = await session.execute(select(KnowledgeMetadata))
    return list(result.scalars().all())


def _parse_json_list(value: str | None) -> list:
    if not value:
        return []
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return [v.strip() for v in value.split(",")]
    except (json.JSONDecodeError, TypeError):
        return [v.strip() for v in value.split(",") if v.strip()]


def _parse_json_dict(value: str | None) -> dict:
    if not value:
        return {}
    return json.loads(value)
