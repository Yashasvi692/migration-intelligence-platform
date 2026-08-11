from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class SemanticSearchResult(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    category: str
    lifecycle_stage: str
    validation_status: str
    score: float


class SemanticSearchResults(BaseModel):
    query: str
    results: list[SemanticSearchResult]
    total: int
    limit: int


class EmbeddingStatus(BaseModel):
    knowledge_item_id: uuid.UUID
    embedded: bool
    model_name: str
    dimension: int
    embedded_at: datetime | None
