from __future__ import annotations

import json
import time
import uuid
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import KnowledgeItem, KnowledgeMetadata
from migration_intelligence.schemas.evidence_package import (
    EvidenceItem,
    EvidencePackage,
    EvidencePackageSummary,
)
from migration_intelligence.schemas.retrieval import (
    CandidateEvidence,
    NormalizedQuery,
    RankedEvidence,
    RetrievalContext,
    RetrievalMetadata,
    RetrievalRequest,
)
from migration_intelligence.services import search_index, semantic_index

_TECH_ALIASES: dict[str, str] = {
    "py": "python",
    "js": "javascript",
    "ts": "typescript",
    "rb": "ruby",
    "mig": "migration",
    "legacy": "legacy_system",
    "mod": "modernization",
}


def normalize_query(request: RetrievalRequest) -> NormalizedQuery:
    raw = request.query.strip().lower()
    resolved: list[str] = []
    for word in raw.split():
        resolved.append(_TECH_ALIASES.get(word, word))
    normalized = " ".join(resolved)

    original_words = raw.split()
    resolved_set = set(resolved)
    original_set = set(original_words)
    actually_resolved = list(resolved_set - original_set)

    return NormalizedQuery(
        original=request.query,
        normalized=normalized,
        technologies=request.technologies,
        aliases_resolved=actually_resolved,
        scope=request.retrieval_scope,
    )


def build_retrieval_context(request: RetrievalRequest) -> RetrievalContext:
    return RetrievalContext(
        project_id=request.project_id,
        technologies=request.technologies,
        migration_objectives=request.migration_objectives,
        architectural_scope=request.retrieval_scope,
        constraints=request.business_constraints,
    )


async def discover_candidates(
    session: AsyncSession,
    request: RetrievalRequest,
) -> list[CandidateEvidence]:
    candidates_map: dict[uuid.UUID, CandidateEvidence] = {}

    kw_results = await search_index.search(
        session,
        request.query,
        category=request.preferred_categories[0]
        if len(request.preferred_categories) == 1
        else None,
        limit=request.max_candidates,
    )

    for r in kw_results.results:
        candidates_map[r.knowledge_item_id] = CandidateEvidence(
            knowledge_item_id=r.knowledge_item_id,
            title=r.title or "",
            category=r.category or "",
            source="keyword_search",
            relevance_score=r.score,
            confidence=_score_to_confidence(r.score),
            validation_status=r.validation_status,
            lifecycle_stage=r.lifecycle_stage,
        )

    try:
        sem_results = await semantic_index.search(
            session,
            request.query,
            limit=request.max_candidates,
        )

        for sr in sem_results.results:
            if sr.knowledge_item_id not in candidates_map:
                candidates_map[sr.knowledge_item_id] = CandidateEvidence(
                    knowledge_item_id=sr.knowledge_item_id,
                    title=sr.title or "",
                    category=sr.category or "",
                    source="semantic_search",
                    relevance_score=sr.score,
                    confidence=_score_to_confidence(sr.score),
                    validation_status=sr.validation_status,
                    lifecycle_stage=sr.lifecycle_stage,
                )
            else:
                existing = candidates_map[sr.knowledge_item_id]
                existing.relevance_score = max(existing.relevance_score, sr.score)
                existing.source = "hybrid"
    except Exception:
        pass

    return list(candidates_map.values())


async def filter_candidates(
    session: AsyncSession,
    candidates: list[CandidateEvidence],
    *,
    category: str | None = None,
    lifecycle_stage: str | None = None,
    validation_status: str | None = None,
    min_relevance: float = 0.0,
) -> list[CandidateEvidence]:
    filtered = []
    for c in candidates:
        if c.relevance_score < min_relevance:
            continue
        if category and c.category != category:
            continue
        if lifecycle_stage and c.lifecycle_stage != lifecycle_stage:
            continue
        if validation_status and c.validation_status != validation_status:
            continue
        filtered.append(c)
    return filtered


async def deduplicate_candidates(
    candidates: list[CandidateEvidence],
) -> list[CandidateEvidence]:
    seen: set[uuid.UUID] = set()
    deduped: list[CandidateEvidence] = []
    for c in candidates:
        if c.knowledge_item_id not in seen:
            seen.add(c.knowledge_item_id)
            deduped.append(c)
    return deduped


async def rank_candidates(
    candidates: list[CandidateEvidence],
    context: RetrievalContext | None = None,
) -> list[RankedEvidence]:
    scored = []
    for c in candidates:
        score = c.relevance_score
        if context and context.technologies:
            tech_bonus = sum(
                0.5 for t in context.technologies if t.lower() in c.title.lower()
            )
            score += tech_bonus
        scored.append(
            RankedEvidence(
                knowledge_item_id=c.knowledge_item_id,
                title=c.title,
                category=c.category,
                relevance_score=round(score, 4),
                confidence=c.confidence,
                rank=0,
                source=c.source,
                validation_status=c.validation_status,
                lifecycle_stage=c.lifecycle_stage,
            )
        )

    scored.sort(key=lambda x: x.relevance_score, reverse=True)
    for i, item in enumerate(scored):
        item.rank = i + 1

    return scored


async def build_evidence_package(
    session: AsyncSession,
    request: RetrievalRequest,
    ranked: list[RankedEvidence],
    metadata: RetrievalMetadata,
) -> EvidencePackage:
    items: list[EvidenceItem] = []
    for r in ranked:
        ki = await session.get(KnowledgeItem, r.knowledge_item_id)
        if ki is None:
            continue
        meta = await _get_metadata(session, r.knowledge_item_id)
        tags = _parse_json_list(meta.tags) if meta else []

        items.append(
            EvidenceItem(
                knowledge_item_id=r.knowledge_item_id,
                title=r.title,
                category=r.category,
                description=ki.description,
                confidence=r.confidence,
                relevance_score=r.relevance_score,
                validation_status=r.validation_status,
                lifecycle_stage=r.lifecycle_stage,
                source=r.source,
                tags=tags,
            )
        )

    quality = _compute_quality(items)
    return EvidencePackage(
        context_summary=_build_context_summary(request),
        items=items,
        total_items=len(items),
        confidence_summary=_summarize_confidence(items),
        quality_score=quality,
        retrieval_metadata=metadata,
    )


async def execute_retrieval(
    session: AsyncSession,
    request: RetrievalRequest,
) -> EvidencePackage:
    start = time.time()
    normalize_query(request)
    context = build_retrieval_context(request)
    metadata = RetrievalMetadata(
        sources_consulted=["keyword_search", "semantic_search"],
    )

    candidates = await discover_candidates(session, request)
    metadata.candidate_count = len(candidates)

    filtered = await filter_candidates(
        session,
        candidates,
        category=request.preferred_categories[0]
        if len(request.preferred_categories) == 1
        else None,
    )

    deduped = await deduplicate_candidates(filtered)
    metadata.duplicates_removed = len(filtered) - len(deduped)

    ranked = await rank_candidates(deduped, context)
    metadata.selected_count = len(ranked)

    package = await build_evidence_package(session, request, ranked, metadata)
    package.retrieval_context = context

    elapsed = (time.time() - start) * 1000
    metadata.retrieval_duration_ms = elapsed
    return package


async def get_evidence_package_summary(
    package: EvidencePackage,
) -> EvidencePackageSummary:
    return EvidencePackageSummary(
        id=package.id,
        total_items=package.total_items,
        quality_score=package.quality_score,
        created_at=package.created_at,
        source_count=len(set(i.source for i in package.items)),
    )


def _score_to_confidence(score: float) -> float:
    if score >= 5.0:
        return 0.9
    if score >= 3.0:
        return 0.7
    if score >= 1.0:
        return 0.5
    return 0.3


def _build_context_summary(request: RetrievalRequest) -> str:
    parts = [f"Query: {request.query}"]
    if request.technologies:
        parts.append(f"Technologies: {', '.join(request.technologies)}")
    if request.migration_objectives:
        parts.append(f"Objectives: {', '.join(request.migration_objectives)}")
    return " | ".join(parts)


def _summarize_confidence(items: list[EvidenceItem]) -> str:
    if not items:
        return "no_evidence"
    avg = sum(i.confidence for i in items) / len(items)
    if avg >= 0.8:
        return "high"
    if avg >= 0.5:
        return "medium"
    return "low"


def _compute_quality(items: list[EvidenceItem]) -> float:
    if not items:
        return 0.0
    relevance = sum(i.relevance_score for i in items) / len(items)
    coverage = min(len(items) / 10.0, 1.0)
    return round((relevance * 0.6 + coverage * 0.4), 4)


async def _get_metadata(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeMetadata | None:
    stmt = select(KnowledgeMetadata).where(
        KnowledgeMetadata.knowledge_item_id == knowledge_item_id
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
