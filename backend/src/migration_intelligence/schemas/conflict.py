import uuid
from enum import Enum

from pydantic import BaseModel


class ConflictType(str, Enum):
    DUPLICATE_TITLE = "duplicate_title"
    CATEGORY_MISMATCH = "category_mismatch"
    DESCRIPTION_CONFLICT = "description_conflict"
    DEPENDENCY_CONFLICT = "dependency_conflict"


class ResolutionPolicy(str, Enum):
    SKIP = "skip"
    OVERWRITE = "overwrite"
    KEEP_EXISTING = "keep_existing"


class Conflict(BaseModel):
    conflict_type: ConflictType
    source_title: str
    existing_item_id: uuid.UUID
    existing_value: str | None = None
    incoming_value: str | None = None
    detail: str | None = None


class ConflictResolutionRequest(BaseModel):
    context_id: uuid.UUID
    conflict_id: str
    resolution_policy: ResolutionPolicy


class ConflictResolutionResult(BaseModel):
    context_id: uuid.UUID
    conflicts: list[Conflict]
    resolved: int
    skipped: int
    errors: list[str]
