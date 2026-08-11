from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class SearchResultItem(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    category: str
    lifecycle_stage: str
    validation_status: str
    score: float


class SearchResults(BaseModel):
    query: str
    results: list[SearchResultItem]
    total: int
    offset: int
    limit: int


class IndexStatus(BaseModel):
    knowledge_item_id: uuid.UUID
    indexed: bool
    indexed_at: datetime | None
