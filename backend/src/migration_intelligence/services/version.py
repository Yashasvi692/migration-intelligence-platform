from dataclasses import dataclass
from datetime import datetime

from .timestamp import now


@dataclass
class VersionInfo:
    version: str
    published_at: datetime | None = None
    published_by: str | None = None
    change_summary: str | None = None
    previous_version: str | None = None


def initial_version(
    published_by: str | None = None,
    change_summary: str | None = None,
) -> VersionInfo:
    return VersionInfo(
        version="1.0",
        published_at=now(),
        published_by=published_by,
        change_summary=change_summary,
    )


def next_version(
    current: VersionInfo,
    published_by: str | None = None,
    change_summary: str | None = None,
) -> VersionInfo:
    parts = current.version.split(".")
    major = int(parts[0])
    minor = int(parts[1]) if len(parts) > 1 else 0
    new_version_str = f"{major}.{minor + 1}"
    return VersionInfo(
        version=new_version_str,
        published_at=now(),
        published_by=published_by,
        change_summary=change_summary,
        previous_version=current.version,
    )
