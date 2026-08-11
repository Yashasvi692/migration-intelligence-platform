import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class EvidenceRecordCreate(BaseModel):
    source_type: str = Field(..., max_length=100)
    source_identifier: str = Field(..., max_length=255)
    source_title: str = Field(..., max_length=255)
    retrieval_timestamp: datetime | None = None
    validation_status: str | None = Field(None, max_length=50)
    confidence: float | None = Field(None, ge=0.0, le=1.0)
    content_reference: str | None = None
    provenance_metadata: str | None = None
    knowledge_item_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None


class EvidenceRecordUpdate(BaseModel):
    source_type: str | None = Field(None, max_length=100)
    source_identifier: str | None = Field(None, max_length=255)
    source_title: str | None = Field(None, max_length=255)
    retrieval_timestamp: datetime | None = None
    validation_status: str | None = Field(None, max_length=50)
    confidence: float | None = Field(None, ge=0.0, le=1.0)
    content_reference: str | None = None
    provenance_metadata: str | None = None
    knowledge_item_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None


class EvidenceRecordResponse(BaseModel):
    id: uuid.UUID
    source_type: str
    source_identifier: str
    source_title: str
    retrieval_timestamp: datetime | None
    validation_status: str | None
    confidence: float | None
    content_reference: str | None
    provenance_metadata: str | None
    knowledge_item_id: uuid.UUID | None
    project_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
