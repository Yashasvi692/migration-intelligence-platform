import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    LifecycleStage,
    ValidationStatus,
)


class KnowledgeItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    knowledge_category: KnowledgeCategory
    description: str | None = None
    confidence_score: float | None = Field(None, ge=0.0, le=1.0)
    validation_status: ValidationStatus = ValidationStatus.DRAFT
    version: str = "1.0"
    lifecycle_stage: LifecycleStage = LifecycleStage.OBSERVED
    publication_date: datetime | None = None
    deprecation_status: str | None = Field(None, max_length=50)


class KnowledgeItemUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=255)
    knowledge_category: KnowledgeCategory | None = None
    description: str | None = None
    confidence_score: float | None = Field(None, ge=0.0, le=1.0)
    validation_status: ValidationStatus | None = None
    version: str | None = Field(None, min_length=1, max_length=20)
    lifecycle_stage: LifecycleStage | None = None
    publication_date: datetime | None = None
    deprecation_status: str | None = Field(None, max_length=50)


class KnowledgeItemResponse(BaseModel):
    id: uuid.UUID
    title: str
    knowledge_category: KnowledgeCategory
    description: str | None
    confidence_score: float | None
    validation_status: ValidationStatus
    version: str
    lifecycle_stage: LifecycleStage
    publication_date: datetime | None
    deprecation_status: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class KnowledgeVersionResponse(BaseModel):
    id: uuid.UUID
    knowledge_item_id: uuid.UUID
    version_number: int
    title: str
    knowledge_category: KnowledgeCategory
    description: str | None
    confidence_score: float | None
    validation_status: ValidationStatus
    lifecycle_stage: LifecycleStage
    publication_date: datetime | None
    deprecation_status: str | None
    change_summary: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DedupMatch(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    knowledge_category: KnowledgeCategory
    similarity_score: float
    matched_fields: list[str]


class DedupResult(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    matches: list[DedupMatch]


class MergeSuggestion(BaseModel):
    source_item_id: uuid.UUID
    source_title: str
    target_item_id: uuid.UUID
    target_title: str
    similarity_score: float
    matched_fields: list[str]
    recommended_action: str = "review_and_merge"
