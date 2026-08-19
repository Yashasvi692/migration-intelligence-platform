import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field

from migration_intelligence.models.knowledge import RelationshipType


class RelationshipCreate(BaseModel):
    source_knowledge_item_id: uuid.UUID
    target_knowledge_item_id: uuid.UUID
    relationship_type: RelationshipType
    confidence: Annotated[float | None, Field(ge=0.0, le=1.0)] = None
    evidence_id: uuid.UUID | None = None


class KnowledgeRelationshipResponse(BaseModel):
    id: uuid.UUID
    source_knowledge_item_id: uuid.UUID
    target_knowledge_item_id: uuid.UUID
    relationship_type: RelationshipType
    confidence: float | None
    evidence_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class GraphNode(BaseModel):
    knowledge_item_id: uuid.UUID
    depth: int


class GraphEdge(BaseModel):
    source_knowledge_item_id: uuid.UUID
    target_knowledge_item_id: uuid.UUID
    relationship_type: RelationshipType
    confidence: float | None


class GraphTraversalResult(BaseModel):
    start_item_id: uuid.UUID
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    total_nodes: int


class PathSegment(BaseModel):
    source_knowledge_item_id: uuid.UUID
    target_knowledge_item_id: uuid.UUID
    relationship_type: RelationshipType


class PathResult(BaseModel):
    found: bool
    path: list[PathSegment]
    length: int
