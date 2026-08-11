import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from migration_intelligence.models.project import ProjectStatus


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    objective: str | None = None
    current_technology: str | None = Field(None, max_length=255)
    target_technology: str | None = Field(None, max_length=255)
    current_version: str | None = Field(None, max_length=50)
    target_version: str | None = Field(None, max_length=50)
    priority: int | None = Field(None, ge=0, le=100)


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    objective: str | None = None
    current_technology: str | None = Field(None, max_length=255)
    target_technology: str | None = Field(None, max_length=255)
    current_version: str | None = Field(None, max_length=50)
    target_version: str | None = Field(None, max_length=50)
    status: ProjectStatus | None = None
    priority: int | None = Field(None, ge=0, le=100)
    completed_at: datetime | None = None


class ProjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    objective: str | None
    current_technology: str | None
    target_technology: str | None
    current_version: str | None
    target_version: str | None
    status: ProjectStatus
    priority: int | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}
