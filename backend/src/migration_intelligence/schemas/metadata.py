from __future__ import annotations

import json
import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator


class MetadataCreate(BaseModel):
    tags: list[str] = []
    labels: dict[str, str] = {}
    authoring_source: str | None = None
    owner: str | None = None
    applicable_technologies: list[str] = []
    applicable_migration_domains: list[str] = []


class MetadataUpdate(BaseModel):
    tags: list[str] | None = None
    labels: dict[str, str] | None = None
    authoring_source: str | None = None
    owner: str | None = None
    applicable_technologies: list[str] | None = None
    applicable_migration_domains: list[str] | None = None


class KnowledgeMetadataResponse(BaseModel):
    id: uuid.UUID
    knowledge_item_id: uuid.UUID
    tags: list[str]
    labels: dict[str, str]
    authoring_source: str | None
    owner: str | None
    applicable_technologies: list[str]
    applicable_migration_domains: list[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @field_validator(
        "tags", "applicable_technologies", "applicable_migration_domains", mode="before"
    )
    @classmethod
    def parse_json_list(cls, v):
        if isinstance(v, str):
            return json.loads(v) if v else []
        return v or []

    @field_validator("labels", mode="before")
    @classmethod
    def parse_json_dict(cls, v):
        if isinstance(v, str):
            return json.loads(v) if v else {}
        return v or {}


class TagSearchResult(BaseModel):
    tag: str
    knowledge_item_ids: list[uuid.UUID]
    count: int


class LabelSearchResult(BaseModel):
    key: str
    value: str
    knowledge_item_ids: list[uuid.UUID]
    count: int
