import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class RetrievalRequest(BaseModel):
    query: str = Field(..., min_length=1)
    project_id: uuid.UUID | None = None
    technologies: list[str] = Field(default_factory=list)
    technology_versions: dict[str, str] = Field(default_factory=dict)
    migration_objectives: list[str] = Field(default_factory=list)
    architectural_characteristics: list[str] = Field(default_factory=list)
    business_constraints: list[str] = Field(default_factory=list)
    retrieval_scope: str | None = None
    preferred_categories: list[str] = Field(default_factory=list)
    max_candidates: int = Field(default=50, ge=1, le=200)


class NormalizedQuery(BaseModel):
    original: str
    normalized: str
    technologies: list[str] = Field(default_factory=list)
    aliases_resolved: list[str] = Field(default_factory=list)
    scope: str | None = None


class RetrievalContext(BaseModel):
    project_id: uuid.UUID | None = None
    technologies: list[str] = Field(default_factory=list)
    migration_objectives: list[str] = Field(default_factory=list)
    architectural_scope: str | None = None
    constraints: list[str] = Field(default_factory=list)


class RetrievalSource(BaseModel):
    source_name: str
    source_type: str = "knowledge_item"
    item_count: int = 0
    retrieval_duration_ms: float = 0.0
    status: str = "completed"


class CandidateEvidence(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    category: str
    description: str | None = None
    source: str = "knowledge_index"
    relevance_score: float = 0.0
    confidence: float = 0.0
    validation_status: str | None = None
    lifecycle_stage: str | None = None
    tags: list[str] = Field(default_factory=list)
    provenance: dict = Field(default_factory=dict)


class RankedEvidence(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    category: str
    relevance_score: float
    confidence: float
    rank: int
    source: str
    explanation: str | None = None
    validation_status: str | None = None
    lifecycle_stage: str | None = None


class RetrievalMetadata(BaseModel):
    retrieval_timestamp: datetime = Field(default_factory=datetime.utcnow)
    sources_consulted: list[str] = Field(default_factory=list)
    candidate_count: int = 0
    selected_count: int = 0
    duplicates_removed: int = 0
    retrieval_duration_ms: float = 0.0
    retrieval_version: str = "1.0"
