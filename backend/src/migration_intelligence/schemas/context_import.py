import uuid
from datetime import datetime

from pydantic import BaseModel


class ContextImportRequest(BaseModel):
    context_id: uuid.UUID


class ViewValidation(BaseModel):
    view_name: str
    has_content: bool
    entity_count: int
    is_parsable: bool
    error: str | None = None


class ImportValidationResult(BaseModel):
    context_id: uuid.UUID
    is_valid: bool
    view_validations: list[ViewValidation]


class ImportedItem(BaseModel):
    knowledge_item_id: uuid.UUID
    title: str
    source_view: str


class ImportedRelationship(BaseModel):
    source_item_id: uuid.UUID
    target_item_id: uuid.UUID
    relationship_type: str


class ContextImportResult(BaseModel):
    context_id: uuid.UUID
    success: bool
    knowledge_items_created: list[ImportedItem]
    relationships_created: list[ImportedRelationship]
    errors: list[str]
    warnings: list[str]
    started_at: datetime
    completed_at: datetime | None = None
