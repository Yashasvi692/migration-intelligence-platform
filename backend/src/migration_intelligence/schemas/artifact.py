import uuid
from datetime import datetime

from pydantic import BaseModel


class IntakeCreate(BaseModel):
    project_id: uuid.UUID
    category: str
    content: str
    source_reference: str | None = None
    connector_reference: str | None = None
    artifact_metadata: str | None = None


class IntakeResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    category: str
    content: str
    source_reference: str | None
    connector_reference: str | None
    artifact_metadata: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
