from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Any, cast

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeEmbedding,
    KnowledgeItem,
    KnowledgeMetadata,
)
from migration_intelligence.schemas.semantic_index import (
    SemanticSearchResult,
    SemanticSearchResults,
)

_MODEL_NAME = "all-MiniLM-L6-v2"
_EMBEDDING_DIMENSION = 384

_model = None
_vector_index: VectorIndex | None = None


class VectorIndex:
    def __init__(self, dimension: int = _EMBEDDING_DIMENSION):
        self.dimension = dimension
        self.vectors: np.ndarray | None = None
        self.ids: list[uuid.UUID] = []

    def build(self, entries: list[tuple[uuid.UUID, bytes]]) -> None:
        self.ids = []
        vecs: list[np.ndarray] = []
        for kid, blob in entries:
            vec = np.frombuffer(blob, dtype=np.float32)
            if vec.shape[0] == self.dimension:
                self.ids.append(kid)
                vecs.append(vec)
        self.vectors = np.array(vecs, dtype=np.float32) if vecs else None

    def search(self, query: np.ndarray, k: int = 100) -> list[tuple[float, uuid.UUID]]:
        if self.vectors is None or self.vectors.shape[0] == 0:
            return []
        scores = np.dot(self.vectors, query)
        top_k = min(k, len(scores))
        top_indices = np.argpartition(scores, -top_k)[-top_k:]
        top_scores = scores[top_indices]
        sorted_order = np.argsort(-top_scores)
        results: list[tuple[float, uuid.UUID]] = []
        for idx in sorted_order:
            results.append((float(top_scores[idx]), self.ids[top_indices[idx]]))
        return results

    def clear(self) -> None:
        self.vectors = None
        self.ids = []


def get_index() -> VectorIndex:
    global _vector_index
    if _vector_index is None:
        _vector_index = VectorIndex()
    return _vector_index


def _load_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def generate_embedding(text: str) -> np.ndarray:
    model = _load_model()
    return cast(np.ndarray, model.encode(text, normalize_embeddings=True))


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))


def _serialize(vector: np.ndarray) -> bytes:
    return vector.astype(np.float32).tobytes()


def _deserialize(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype=np.float32)


def _build_embedding_text(item: KnowledgeItem, meta: KnowledgeMetadata | None) -> str:
    parts = [item.title or ""]
    if item.description:
        parts.append(item.description)
    parts.append(item.knowledge_category.value if item.knowledge_category else "")
    if meta:
        tags = _parse_json_list(meta.tags)
        parts.extend(tags)
        labels = _parse_json_dict(meta.labels)
        parts.extend(f"{k} {v}" for k, v in labels.items())
    return " ".join(parts)


_CONTENT_FIELDS = frozenset({"title", "description", "knowledge_category"})


@dataclass
class EmbeddingResult:
    success: bool
    knowledge_item_id: uuid.UUID
    message: str


async def incremental_update(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
    changed_fields: set[str] | None = None,
) -> EmbeddingResult:
    if changed_fields is None or (changed_fields & _CONTENT_FIELDS):
        return await index_item(session, knowledge_item_id)

    return EmbeddingResult(
        success=True,
        knowledge_item_id=knowledge_item_id,
        message="No embedding update needed (content unchanged).",
    )


async def index_item(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> EmbeddingResult:
    item = await session.get(KnowledgeItem, knowledge_item_id)
    if item is None:
        return EmbeddingResult(
            success=False,
            knowledge_item_id=knowledge_item_id,
            message="Knowledge item not found.",
        )

    meta = await _get_metadata(session, knowledge_item_id)
    text = _build_embedding_text(item, meta)

    vector = generate_embedding(text)
    blob = _serialize(vector)

    existing = await _get_embedding_record(session, knowledge_item_id)
    if existing is not None:
        existing.embedding = blob
        existing.model_name = _MODEL_NAME
        existing.dimension = _EMBEDDING_DIMENSION
    else:
        entry = KnowledgeEmbedding(
            knowledge_item_id=knowledge_item_id,
            embedding=blob,
            model_name=_MODEL_NAME,
            dimension=_EMBEDDING_DIMENSION,
        )
        session.add(entry)

    await session.commit()
    get_index().clear()
    return EmbeddingResult(
        success=True,
        knowledge_item_id=knowledge_item_id,
        message=f"Embedding generated for '{item.title}'.",
    )


async def reindex_all(session: AsyncSession) -> int:
    stmt = select(KnowledgeItem)
    result = await session.execute(stmt)
    items = list(result.scalars().all())
    count = 0
    for item in items:
        emb_result = await index_item(session, item.id)
        if emb_result.success:
            count += 1
    return count


async def build_index(session: AsyncSession) -> None:
    stmt = select(KnowledgeEmbedding.knowledge_item_id, KnowledgeEmbedding.embedding)
    result = await session.execute(stmt)
    entries = result.all()
    idx = get_index()
    idx.build(cast(list[tuple[uuid.UUID, bytes]], list(entries)))


async def search(
    session: AsyncSession,
    query: str,
    *,
    category: str | None = None,
    lifecycle_stage: str | None = None,
    validation_status: str | None = None,
    limit: int = 100,
) -> SemanticSearchResults:
    query_vector = generate_embedding(query)

    idx = get_index()
    if idx.vectors is None:
        await build_index(session)

    scored = idx.search(query_vector, k=limit * 2)

    items: list[SemanticSearchResult] = []
    for score, kid in scored:
        ki = await session.get(KnowledgeItem, kid)
        if ki is None:
            continue
        if category and (ki.knowledge_category.value != category):
            continue
        if lifecycle_stage and (ki.lifecycle_stage.value != lifecycle_stage):
            continue
        if validation_status and (ki.validation_status.value != validation_status):
            continue
        items.append(
            SemanticSearchResult(
                knowledge_item_id=ki.id,
                title=ki.title,
                category=ki.knowledge_category.value,
                lifecycle_stage=ki.lifecycle_stage.value,
                validation_status=ki.validation_status.value,
                score=round(score, 6),
            )
        )
        if len(items) >= limit:
            break

    return SemanticSearchResults(
        query=query,
        results=items,
        total=len(items),
        limit=limit,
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


async def _get_embedding_record(
    session: AsyncSession,
    knowledge_item_id: uuid.UUID,
) -> KnowledgeEmbedding | None:
    stmt = select(KnowledgeEmbedding).where(
        KnowledgeEmbedding.knowledge_item_id == knowledge_item_id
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
