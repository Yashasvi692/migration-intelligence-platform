from __future__ import annotations

import uuid
from collections import deque

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeRelationship,
    RelationshipType,
)
from migration_intelligence.schemas.relationship import (
    GraphEdge,
    GraphNode,
    GraphTraversalResult,
    KnowledgeRelationshipResponse,
    PathResult,
    PathSegment,
    RelationshipCreate,
)


async def create_relationship(
    session: AsyncSession,
    data: RelationshipCreate,
) -> KnowledgeRelationshipResponse | None:
    source = await session.get(KnowledgeItem, data.source_knowledge_item_id)
    if source is None:
        return None
    target = await session.get(KnowledgeItem, data.target_knowledge_item_id)
    if target is None:
        return None

    rel = KnowledgeRelationship(**data.model_dump())
    session.add(rel)
    await session.commit()
    await session.refresh(rel)
    return KnowledgeRelationshipResponse.model_validate(rel)


async def get_relationship(
    session: AsyncSession,
    relationship_id: uuid.UUID,
) -> KnowledgeRelationshipResponse | None:
    rel = await session.get(KnowledgeRelationship, relationship_id)
    if rel is None:
        return None
    return KnowledgeRelationshipResponse.model_validate(rel)


async def delete_relationship(
    session: AsyncSession,
    relationship_id: uuid.UUID,
) -> bool:
    rel = await session.get(KnowledgeRelationship, relationship_id)
    if rel is None:
        return False
    await session.delete(rel)
    await session.commit()
    return True


async def get_item_relationships(
    session: AsyncSession,
    item_id: uuid.UUID,
) -> list[KnowledgeRelationshipResponse]:
    stmt = (
        select(KnowledgeRelationship)
        .where(
            (KnowledgeRelationship.source_knowledge_item_id == item_id)
            | (KnowledgeRelationship.target_knowledge_item_id == item_id)
        )
        .order_by(KnowledgeRelationship.created_at.desc())
    )
    result = await session.execute(stmt)
    rels = list(result.scalars().all())
    return [KnowledgeRelationshipResponse.model_validate(r) for r in rels]


async def traverse_graph(
    session: AsyncSession,
    start_item_id: uuid.UUID,
    max_depth: int = 3,
) -> GraphTraversalResult:
    visited: set[uuid.UUID] = set()
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    seen_edges: set[tuple[uuid.UUID, uuid.UUID, str]] = set()
    queue: deque[tuple[uuid.UUID, int]] = deque()
    queue.append((start_item_id, 0))
    visited.add(start_item_id)
    nodes.append(GraphNode(knowledge_item_id=start_item_id, depth=0))

    while queue:
        current_id, depth = queue.popleft()
        if depth >= max_depth:
            continue

        stmt = select(KnowledgeRelationship).where(
            (KnowledgeRelationship.source_knowledge_item_id == current_id)
            | (KnowledgeRelationship.target_knowledge_item_id == current_id)
        )
        result = await session.execute(stmt)
        rels = list(result.scalars().all())

        for rel in rels:
            edge_key = (
                rel.source_knowledge_item_id,
                rel.target_knowledge_item_id,
                rel.relationship_type.value,
            )
            if edge_key not in seen_edges:
                seen_edges.add(edge_key)
                edges.append(
                    GraphEdge(
                        source_knowledge_item_id=rel.source_knowledge_item_id,
                        target_knowledge_item_id=rel.target_knowledge_item_id,
                        relationship_type=rel.relationship_type,
                        confidence=rel.confidence,
                    )
                )

            neighbor_id: uuid.UUID
            if rel.source_knowledge_item_id == current_id:
                neighbor_id = rel.target_knowledge_item_id
            else:
                neighbor_id = rel.source_knowledge_item_id

            if neighbor_id not in visited:
                visited.add(neighbor_id)
                nodes.append(GraphNode(knowledge_item_id=neighbor_id, depth=depth + 1))
                queue.append((neighbor_id, depth + 1))

    return GraphTraversalResult(
        start_item_id=start_item_id,
        nodes=nodes,
        edges=edges,
        total_nodes=len(nodes),
    )


async def find_path(
    session: AsyncSession,
    source_id: uuid.UUID,
    target_id: uuid.UUID,
    max_depth: int = 5,
) -> PathResult:
    if source_id == target_id:
        return PathResult(found=True, path=[], length=0)

    parent: dict[uuid.UUID, tuple[uuid.UUID, RelationshipType] | None] = {
        source_id: None
    }
    queue: deque[uuid.UUID] = deque([source_id])

    while queue:
        current_id = queue.popleft()
        depth = _get_depth(parent, current_id, source_id)
        if depth >= max_depth:
            continue

        stmt = select(KnowledgeRelationship).where(
            (KnowledgeRelationship.source_knowledge_item_id == current_id)
            | (KnowledgeRelationship.target_knowledge_item_id == current_id)
        )
        result = await session.execute(stmt)
        rels = list(result.scalars().all())

        for rel in rels:
            neighbor_id: uuid.UUID
            if rel.source_knowledge_item_id == current_id:
                neighbor_id = rel.target_knowledge_item_id
            else:
                neighbor_id = rel.source_knowledge_item_id

            if neighbor_id not in parent:
                parent[neighbor_id] = (current_id, rel.relationship_type)
                if neighbor_id == target_id:
                    return _build_path(parent, source_id, target_id)
                queue.append(neighbor_id)

    return PathResult(found=False, path=[], length=0)


def _get_depth(
    parent: dict,
    node_id: uuid.UUID,
    root_id: uuid.UUID,
) -> int:
    depth = 0
    current = node_id
    while current != root_id:
        entry = parent.get(current)
        if entry is None:
            break
        current = entry[0]
        depth += 1
    return depth


def _build_path(
    parent: dict[uuid.UUID, tuple[uuid.UUID, RelationshipType] | None],
    source_id: uuid.UUID,
    target_id: uuid.UUID,
) -> PathResult:
    segments: list[PathSegment] = []
    current = target_id
    while current != source_id:
        entry = parent.get(current)
        if entry is None:
            break
        prev_id, rel_type = entry
        segments.append(
            PathSegment(
                source_knowledge_item_id=prev_id,
                target_knowledge_item_id=current,
                relationship_type=rel_type,
            )
        )
        current = prev_id
    segments.reverse()
    return PathResult(
        found=True,
        path=segments,
        length=len(segments),
    )
