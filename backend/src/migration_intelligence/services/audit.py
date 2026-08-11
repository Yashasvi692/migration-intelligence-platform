from dataclasses import dataclass
from datetime import datetime

from .timestamp import now


@dataclass
class AuditMetadata:
    created_by: str | None = None
    modified_by: str | None = None
    created_at: datetime | None = None
    modified_at: datetime | None = None


def create_audit_metadata(created_by: str | None = None) -> AuditMetadata:
    timestamp = now()
    return AuditMetadata(
        created_by=created_by,
        modified_by=created_by,
        created_at=timestamp,
        modified_at=timestamp,
    )


def update_audit_metadata(
    metadata: AuditMetadata,
    modified_by: str | None = None,
) -> AuditMetadata:
    metadata.modified_by = modified_by
    metadata.modified_at = now()
    return metadata
