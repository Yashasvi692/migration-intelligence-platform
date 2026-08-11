from __future__ import annotations

import json
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeMetadata,
    KnowledgeRelationship,
    LifecycleStage,
)
from migration_intelligence.schemas.recommendation import (
    RecommendationItem,
    RecommendationResult,
)
from migration_intelligence.services.knowledge_dedup import _compute_similarity


async def recommend_related(
    session: AsyncSession,
    item_id: uuid.UUID,
    *,
    max_results: int = 10,
    include_relationship_neighbors: bool = True,
    include_same_category: bool = True,
    include_same_author: bool = True,
    include_content_similar: bool = True,
) -> RecommendationResult:
    source = await session.get(KnowledgeItem, item_id)
    if source is None:
        return RecommendationResult(
            source_item_id=item_id,
            source_title="",
            recommendations=[],
            total=0,
        )

    candidates: dict[uuid.UUID, tuple[float, str]] = {}

    if include_relationship_neighbors:
        await _add_relationship_neighbors(session, item_id, candidates)

    if include_same_category or include_same_author or include_content_similar:
        await _add_content_candidates(
            session,
            source,
            item_id,
            candidates,
            include_same_category=include_same_category,
            include_same_author=include_same_author,
            include_content_similar=include_content_similar,
        )

    recommendation_items = []
    for cid, (score, reason) in candidates.items():
        citem = await session.get(KnowledgeItem, cid)
        if citem is None:
            continue
        if citem.lifecycle_stage in (
            LifecycleStage.SUPERSEDED,
            LifecycleStage.ARCHIVED,
            LifecycleStage.DELETED,
        ):
            continue
        recommendation_items.append(
            RecommendationItem(
                knowledge_item_id=citem.id,
                title=citem.title,
                knowledge_category=citem.knowledge_category,
                description=citem.description,
                lifecycle_stage=citem.lifecycle_stage,
                validation_status=citem.validation_status,
                score=score,
                reason=reason,
            )
        )

    recommendation_items.sort(key=lambda r: r.score, reverse=True)
    recommendation_items = recommendation_items[:max_results]

    return RecommendationResult(
        source_item_id=item_id,
        source_title=source.title,
        recommendations=recommendation_items,
        total=len(recommendation_items),
    )


async def _add_relationship_neighbors(
    session: AsyncSession,
    item_id: uuid.UUID,
    candidates: dict[uuid.UUID, tuple[float, str]],
) -> None:
    stmt = select(KnowledgeRelationship).where(
        (KnowledgeRelationship.source_knowledge_item_id == item_id)
        | (KnowledgeRelationship.target_knowledge_item_id == item_id)
    )
    result = await session.execute(stmt)
    rels = list(result.scalars().all())

    for rel in rels:
        neighbor = (
            rel.target_knowledge_item_id
            if rel.source_knowledge_item_id == item_id
            else rel.source_knowledge_item_id
        )
        existing = candidates.get(neighbor, (0.0, ""))
        candidates[neighbor] = (
            existing[0] + 0.8,
            existing[1] or f"Related via {rel.relationship_type.value}",
        )


async def _add_content_candidates(
    session: AsyncSession,
    source: KnowledgeItem,
    item_id: uuid.UUID,
    candidates: dict[uuid.UUID, tuple[float, str]],
    *,
    include_same_category: bool,
    include_same_author: bool,
    include_content_similar: bool,
) -> None:
    source_meta = await _get_metadata(session, item_id)
    source_tags: set[str] = set()
    if source_meta and source_meta.tags:
        source_tags = _parse_tags(source_meta.tags)

    stmt = select(KnowledgeItem).where(KnowledgeItem.id != item_id)
    result = await session.execute(stmt)
    others = list(result.scalars().all())

    for other in others:
        score = 0.0
        reasons: list[str] = []

        if (
            include_same_category
            and other.knowledge_category == source.knowledge_category
        ):
            score += 0.3
            reasons.append("same category")

        if include_same_author or include_content_similar:
            other_meta = await _get_metadata(session, other.id)
            if other_meta:
                if (
                    include_same_author
                    and source_meta
                    and other_meta.authoring_source == source_meta.authoring_source
                ):
                    if other_meta.authoring_source:
                        score += 0.2
                        reasons.append("same authoring source")

                if include_content_similar and source_meta and other_meta.tags:
                    other_tags = _parse_tags(other_meta.tags)
                    if source_tags and other_tags:
                        overlap = source_tags & other_tags
                        if overlap:
                            tag_score = len(overlap) / max(
                                len(source_tags), len(other_tags)
                            )
                            score += tag_score * 0.3
                            reasons.append(
                                f"shared tags: {', '.join(sorted(overlap)[:3])}"
                            )

        if include_content_similar:
            sim_score, sim_fields = _compute_similarity(source, other)
            if sim_score >= 0.3:
                score += sim_score * 0.5
                reasons.append("content similarity")

        if score > 0:
            existing = candidates.get(other.id, (0.0, ""))
            candidates[other.id] = (
                existing[0] + score,
                "; ".join(reasons),
            )


def _parse_tags(raw: str) -> set[str]:
    raw_stripped = raw.strip()
    if raw_stripped.startswith("["):
        try:
            return {t.strip().lower() for t in json.loads(raw_stripped) if t}
        except (json.JSONDecodeError, TypeError):
            pass
    return {t.strip().lower() for t in raw_stripped.split(",") if t.strip()}


async def _get_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeMetadata | None:
    stmt = select(KnowledgeMetadata).where(
        KnowledgeMetadata.knowledge_item_id == knowledge_item_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
