import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class TechnologyVersionCreate(BaseModel):
    version: str = Field(..., min_length=1, max_length=50)
    release_date: date | None = None
    end_of_support_date: date | None = None
    lifecycle_state: str | None = Field(None, max_length=50)
    release_notes_reference: str | None = None


class TechnologyVersionUpdate(BaseModel):
    version: str | None = Field(None, min_length=1, max_length=50)
    release_date: date | None = None
    end_of_support_date: date | None = None
    lifecycle_state: str | None = Field(None, max_length=50)
    release_notes_reference: str | None = None


class TechnologyVersionResponse(BaseModel):
    id: uuid.UUID
    technology_id: uuid.UUID
    version: str
    release_date: date | None
    end_of_support_date: date | None
    lifecycle_state: str | None
    release_notes_reference: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TechnologyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    category: str = Field(..., min_length=1, max_length=255)
    vendor: str | None = Field(None, max_length=255)
    description: str | None = None
    lifecycle_status: str | None = Field(None, max_length=50)


class TechnologyUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    category: str | None = Field(None, min_length=1, max_length=255)
    vendor: str | None = Field(None, max_length=255)
    description: str | None = None
    lifecycle_status: str | None = Field(None, max_length=50)


class TechnologyResponse(BaseModel):
    id: uuid.UUID
    name: str
    category: str
    vendor: str | None
    description: str | None
    lifecycle_status: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TechnologyWithVersionsResponse(TechnologyResponse):
    versions: list[TechnologyVersionResponse] = []
