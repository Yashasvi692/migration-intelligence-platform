import uuid
from datetime import datetime

from pydantic import BaseModel


class ContextCreate(BaseModel):
    project_id: uuid.UUID
    project_view: str | None = None
    technology_view: str | None = None
    version_view: str | None = None
    dependency_view: str | None = None
    configuration_view: str | None = None
    infrastructure_view: str | None = None
    architecture_view: str | None = None
    metadata_view: str | None = None
    confidence_view: str | None = None
    traceability_view: str | None = None


class ContextUpdate(BaseModel):
    project_view: str | None = None
    technology_view: str | None = None
    version_view: str | None = None
    dependency_view: str | None = None
    configuration_view: str | None = None
    infrastructure_view: str | None = None
    architecture_view: str | None = None
    metadata_view: str | None = None
    confidence_view: str | None = None
    traceability_view: str | None = None


class ContextResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    project_view: str | None
    technology_view: str | None
    version_view: str | None
    dependency_view: str | None
    configuration_view: str | None
    infrastructure_view: str | None
    architecture_view: str | None
    metadata_view: str | None
    confidence_view: str | None
    traceability_view: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContextVersionResponse(BaseModel):
    id: uuid.UUID
    context_id: uuid.UUID
    version_number: int
    project_view: str | None
    technology_view: str | None
    version_view: str | None
    dependency_view: str | None
    configuration_view: str | None
    infrastructure_view: str | None
    architecture_view: str | None
    metadata_view: str | None
    confidence_view: str | None
    traceability_view: str | None
    change_summary: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
