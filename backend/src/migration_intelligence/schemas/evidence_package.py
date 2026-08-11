import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from migration_intelligence.schemas.retrieval import (
    RetrievalContext,
    RetrievalMetadata,
)


class EvidenceItem(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    category: str
    description: str | None = None
    confidence: float = 0.0
    relevance_score: float = 0.0
    validation_status: str | None = None
    lifecycle_stage: str | None = None
    source: str = "knowledge_index"
    tags: list[str] = Field(default_factory=list)
    provenance: dict = Field(default_factory=dict)
    relationships: list[dict] = Field(default_factory=list)


class EvidencePackage(BaseModel):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    retrieval_request_id: uuid.UUID | None = None
    context_summary: str | None = None
    items: list[EvidenceItem] = Field(default_factory=list)
    total_items: int = 0
    confidence_summary: str | None = None
    quality_score: float = 0.0
    retrieval_metadata: RetrievalMetadata = Field(default_factory=RetrievalMetadata)
    retrieval_context: RetrievalContext | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}


class EvidencePackageSummary(BaseModel):
    id: uuid.UUID
    total_items: int
    quality_score: float
    created_at: datetime
    source_count: int = 0
