from dataclasses import dataclass
from datetime import datetime

from .timestamp import now


@dataclass
class ArchiveInfo:
    is_archived: bool = False
    archived_at: datetime | None = None
    archived_by: str | None = None


def archive(archived_by: str | None = None) -> ArchiveInfo:
    return ArchiveInfo(
        is_archived=True,
        archived_at=now(),
        archived_by=archived_by,
    )


def restore() -> ArchiveInfo:
    return ArchiveInfo()


def is_archived(info: ArchiveInfo) -> bool:
    return info.is_archived
