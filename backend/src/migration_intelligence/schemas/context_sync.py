import uuid
from datetime import datetime

from pydantic import BaseModel


class SyncChange(BaseModel):
    change_type: str
    view_name: str
    entity_name: str
    detail: str | None = None


class IncrementalSyncRequest(BaseModel):
    context_id: uuid.UUID
    previous_version_number: int | None = None


class IncrementalSyncResult(BaseModel):
    context_id: uuid.UUID
    current_version_number: int
    previous_version_number: int | None
    success: bool
    changes: list[SyncChange]
    knowledge_items_created: int
    relationships_created: int
    knowledge_items_updated: int
    errors: list[str]
    warnings: list[str]
    started_at: datetime
    completed_at: datetime | None = None
