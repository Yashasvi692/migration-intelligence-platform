import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ProjectConfigurationCreate(BaseModel):
    source_technology: str | None = Field(None, max_length=255)
    target_technology: str | None = Field(None, max_length=255)
    source_version: str | None = Field(None, max_length=50)
    target_version: str | None = Field(None, max_length=50)
    migration_scope: str | None = None
    preferences: dict[str, Any] | None = None
    settings: dict[str, Any] | None = None


class ProjectConfigurationUpdate(BaseModel):
    source_technology: str | None = Field(None, max_length=255)
    target_technology: str | None = Field(None, max_length=255)
    source_version: str | None = Field(None, max_length=50)
    target_version: str | None = Field(None, max_length=50)
    migration_scope: str | None = None
    preferences: dict[str, Any] | None = None
    settings: dict[str, Any] | None = None


class ProjectConfigurationResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    source_technology: str | None
    target_technology: str | None
    source_version: str | None
    target_version: str | None
    migration_scope: str | None
    preferences: dict[str, Any] | None
    settings: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
