import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeSearchIndex,
)
from migration_intelligence.schemas.knowledge import (
    DedupMatch,
    DedupResult,
    MergeSuggestion,
)


def _tokenize(text: str) -> set[str]:
    return set(text.lower().split())


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    intersection = a & b
    union = a | b
    return len(intersection) / len(union) if union else 0.0


def _compute_similarity(
    item_a: KnowledgeItem,
    item_b: KnowledgeItem,
    content_a: KnowledgeSearchIndex | None = None,
    content_b: KnowledgeSearchIndex | None = None,
) -> tuple[float, list[str]]:
    matched: list[str] = []
    title_tokens_a = _tokenize(item_a.title or "")
    title_tokens_b = _tokenize(item_b.title or "")
    title_sim = _jaccard_similarity(title_tokens_a, title_tokens_b)
    if title_sim > 0.0:
        matched.append("title")

    desc_a = item_a.description or ""
    desc_b = item_b.description or ""
    desc_tokens_a = _tokenize(desc_a)
    desc_tokens_b = _tokenize(desc_b)
    desc_sim = _jaccard_similarity(desc_tokens_a, desc_tokens_b)
    if desc_sim > 0.0:
        matched.append("description")

    category_bonus = 0.0
    if item_a.knowledge_category == item_b.knowledge_category:
        category_bonus = 0.1
        matched.append("knowledge_category")

    content_sim = 0.0
    if content_a and content_b:
        content_tokens_a = _tokenize(content_a.content_text or "")
        content_tokens_b = _tokenize(content_b.content_text or "")
        content_sim = _jaccard_similarity(content_tokens_a, content_tokens_b)
        if content_sim > 0.0:
            matched.append("content")

    score = title_sim * 0.5 + desc_sim * 0.2 + content_sim * 0.2 + category_bonus
    return min(score, 1.0), matched


async def find_duplicates(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID | None = None,
    threshold: float = 0.7,
) -> Sequence[DedupResult]:
    if knowledge_item_id is not None:
        stmt = select(KnowledgeItem).where(KnowledgeItem.id == knowledge_item_id)
        result = await session.execute(stmt)
        target = result.scalar_one_or_none()
        if target is None:
            return []
        candidates = await _find_candidates(session, target, threshold)
        return candidates
    all_items = await _load_all_items(session)
    results: dict[uuid.UUID, list[DedupMatch]] = {}
    seen: set[tuple[uuid.UUID, uuid.UUID]] = set()
    for i in range(len(all_items)):
        for j in range(i + 1, len(all_items)):
            a, b = all_items[i], all_items[j]
            key = (a.id, b.id) if a.id < b.id else (b.id, a.id)
            if key in seen:
                continue
            seen.add(key)
            match = await _compare_pair(session, a, b, threshold)
            if match is not None:
                results.setdefault(a.id, []).append(match)
                reverse = DedupMatch(
                    knowledge_item_id=a.id,
                    title=a.title,
                    knowledge_category=a.knowledge_category,
                    similarity_score=match.similarity_score,
                    matched_fields=list(match.matched_fields),
                )
                results.setdefault(b.id, []).append(reverse)
    return [
        DedupResult(
            knowledge_item_id=item_id,
            title=next((it.title for it in all_items if it.id == item_id), ""),
            matches=matches,
        )
        for item_id, matches in results.items()
    ]


async def _find_candidates(
    session: AsyncSession,
    target: KnowledgeItem,
    threshold: float,
) -> Sequence[DedupResult]:
    all_items = await _load_all_items(session)
    matches: list[DedupMatch] = []
    for other in all_items:
        if other.id == target.id:
            continue
        match = await _compare_pair(session, target, other, threshold)
        if match is not None:
            matches.append(match)
    if not matches:
        return []
    return [
        DedupResult(
            knowledge_item_id=target.id,
            title=target.title,
            matches=matches,
        )
    ]


async def _load_all_items(session: AsyncSession) -> Sequence[KnowledgeItem]:
    stmt = select(KnowledgeItem)
    result = await session.execute(stmt)
    return result.scalars().all()


async def _compare_pair(
    session: AsyncSession,
    a: KnowledgeItem,
    b: KnowledgeItem,
    threshold: float,
) -> DedupMatch | None:
    index_a = await _load_index(session, a.id)
    index_b = await _load_index(session, b.id)
    score, matched_fields = _compute_similarity(a, b, index_a, index_b)
    if score >= threshold:
        return DedupMatch(
            knowledge_item_id=b.id,
            title=b.title,
            knowledge_category=b.knowledge_category,
            similarity_score=round(score, 4),
            matched_fields=matched_fields,
        )
    return None


async def _load_index(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeSearchIndex | None:
    stmt = select(KnowledgeSearchIndex).where(
        KnowledgeSearchIndex.knowledge_item_id == knowledge_item_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def generate_merge_suggestions(
    duplicates: Sequence[DedupResult],
) -> list[MergeSuggestion]:
    suggestions: list[MergeSuggestion] = []
    seen: set[tuple[uuid.UUID, uuid.UUID]] = set()
    for result in duplicates:
        for match in result.matches:
            pair = (
                (result.knowledge_item_id, match.knowledge_item_id)
                if result.knowledge_item_id < match.knowledge_item_id
                else (match.knowledge_item_id, result.knowledge_item_id)
            )
            if pair in seen:
                continue
            seen.add(pair)
            suggestions.append(
                MergeSuggestion(
                    source_item_id=result.knowledge_item_id,
                    source_title=result.title,
                    target_item_id=match.knowledge_item_id,
                    target_title=match.title,
                    similarity_score=match.similarity_score,
                    matched_fields=list(match.matched_fields),
                )
            )
    suggestions.sort(key=lambda s: s.similarity_score, reverse=True)
    return suggestions
