import uuid
from dataclasses import dataclass
from typing import Any

from migration_intelligence.models.context import Context, ContextVersion
from migration_intelligence.schemas.context import ContextVersionResponse


@dataclass
class VersionSnapshot:
    version_number: int
    change_summary: str


VIEW_FIELDS: list[str] = [
    "project_view",
    "technology_view",
    "version_view",
    "dependency_view",
    "configuration_view",
    "infrastructure_view",
    "architecture_view",
    "metadata_view",
    "confidence_view",
    "traceability_view",
]


def _copy_views(context: Context) -> dict[str, str | None]:
    return {f: getattr(context, f, None) for f in VIEW_FIELDS}


async def create_snapshot(
    context: Context,
    change_summary: str,
    version_number: int,
    *,
    context_repo: Any,
) -> VersionSnapshot:
    views = _copy_views(context)
    version = ContextVersion(
        context_id=context.id,
        version_number=version_number,
        change_summary=change_summary,
        **views,
    )
    session = context_repo.session
    session.add(version)
    await session.commit()
    return VersionSnapshot(
        version_number=version_number,
        change_summary=change_summary,
    )


async def get_version_history(
    context_id: uuid.UUID,
    *,
    context_repo: Any,
) -> list[ContextVersionResponse]:
    versions = await context_repo.get_version_history(context_id)
    return [ContextVersionResponse.model_validate(v) for v in versions]


async def get_version(
    context_id: uuid.UUID,
    version_number: int,
    *,
    context_repo: Any,
) -> ContextVersionResponse | None:
    version = await context_repo.get_version(context_id, version_number)
    if version is None:
        return None
    return ContextVersionResponse.model_validate(version)
