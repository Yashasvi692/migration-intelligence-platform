from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    LifecycleStage,
    ValidationStatus,
)


class RecommendationItem(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    knowledge_category: KnowledgeCategory
    description: str | None = None
    lifecycle_stage: LifecycleStage
    validation_status: ValidationStatus
    score: float = Field(..., ge=0.0)
    reason: str


class RecommendationResult(BaseModel):
    source_item_id: uuid.UUID
    source_title: str
    recommendations: list[RecommendationItem]
    total: int
