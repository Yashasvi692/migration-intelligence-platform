import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    LifecycleStage,
    ValidationStatus,
)


class KnowledgeQueryParams(BaseModel):
    knowledge_category: list[KnowledgeCategory] | None = None
    lifecycle_stage: list[LifecycleStage] | None = None
    validation_status: list[ValidationStatus] | None = None
    confidence_min: float | None = Field(None, ge=0.0, le=1.0)
    confidence_max: float | None = Field(None, ge=0.0, le=1.0)
    version: str | None = Field(None, max_length=20)
    deprecation_status: str | None = Field(None, max_length=50)
    tags: str | None = Field(None, max_length=255)
    labels: str | None = Field(None, max_length=255)
    authoring_source: str | None = Field(None, max_length=255)
    owner: str | None = Field(None, max_length=255)
    applicable_technologies: str | None = Field(None, max_length=255)
    applicable_domains: str | None = Field(None, max_length=255)
    search_text: str | None = Field(None, max_length=500)
    related_to_item_id: uuid.UUID | None = None
    offset: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)


class QueryResultItem(BaseModel):
    id: uuid.UUID
    title: str
    knowledge_category: KnowledgeCategory
    description: str | None
    confidence_score: float | None
    validation_status: ValidationStatus
    lifecycle_stage: LifecycleStage
    version: str
    publication_date: datetime | None
    deprecation_status: str | None
    created_at: datetime
    updated_at: datetime
    tags: str | None = None
    labels: str | None = None
    authoring_source: str | None = None
    owner: str | None = None
    applicable_technologies: str | None = None
    applicable_domains: str | None = None
    evidence_count: int = 0
    relationship_count: int = 0

    model_config = {"from_attributes": True}


class QueryResult(BaseModel):
    items: list[QueryResultItem]
    total: int
    offset: int
    limit: int
