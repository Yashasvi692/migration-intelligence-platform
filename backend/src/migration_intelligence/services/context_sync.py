import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.context import Context, ContextVersion
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    RelationshipType,
)
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.schemas.context_sync import (
    IncrementalSyncResult,
    SyncChange,
)
from migration_intelligence.schemas.relationship import RelationshipCreate
from migration_intelligence.services.knowledge import create_knowledge_item
from migration_intelligence.services.relationships import create_relationship


async def incremental_sync(
    session: AsyncSession,
    context_id: uuid.UUID,
    previous_version_number: int | None = None,
) -> IncrementalSyncResult:
    started_at = datetime.now(timezone.utc)
    result = IncrementalSyncResult(
        context_id=context_id,
        current_version_number=0,
        previous_version_number=previous_version_number,
        success=False,
        changes=[],
        knowledge_items_created=0,
        relationships_created=0,
        knowledge_items_updated=0,
        errors=[],
        warnings=[],
        started_at=started_at,
    )

    context = await session.get(Context, context_id)
    if context is None:
        result.errors.append(f"Context {context_id} not found.")
        result.completed_at = datetime.now(timezone.utc)
        return result

    versions = await _get_versions(session, context_id)
    current_version = versions[-1] if versions else None
    result.current_version_number = (
        current_version.version_number if current_version else 0
    )

    if (
        previous_version_number is not None
        and previous_version_number >= result.current_version_number
    ):
        result.success = True
        result.completed_at = datetime.now(timezone.utc)
        return result

    prev_views: dict[str, str | None] = {}
    if previous_version_number is not None:
        prev_version = await _get_version_by_number(
            session, context_id, previous_version_number
        )
        if prev_version:
            prev_views = {
                "technology_view": prev_version.technology_view,
                "dependency_view": prev_version.dependency_view,
                "version_view": prev_version.version_view,
                "infrastructure_view": prev_version.infrastructure_view,
                "architecture_view": prev_version.architecture_view,
            }

    cur_views = {
        "technology_view": context.technology_view,
        "dependency_view": context.dependency_view,
        "version_view": context.version_view,
        "infrastructure_view": context.infrastructure_view,
        "architecture_view": context.architecture_view,
    }

    new_technologies: list[tuple[str, str, str | None]] = []

    for view_name in (
        "technology_view",
        "version_view",
        "infrastructure_view",
        "architecture_view",
    ):
        cur_raw = cur_views.get(view_name)
        prev_raw = prev_views.get(view_name)

        if not cur_raw:
            continue

        try:
            cur_entities = json.loads(cur_raw)
            if not isinstance(cur_entities, list):
                continue
        except (json.JSONDecodeError, TypeError):
            continue

        try:
            prev_entities = json.loads(prev_raw) if prev_raw else []
            if not isinstance(prev_entities, list):
                prev_entities = []
        except (json.JSONDecodeError, TypeError):
            prev_entities = []

        prev_names = {
            (e.get("canonical_name") or e.get("name", "")).lower()
            for e in prev_entities
            if e
        }

        for entity in cur_entities:
            name = entity.get("canonical_name") or entity.get("name", "")
            if not name:
                continue
            if name.lower() in prev_names:
                continue
            cat_str = entity.get("category", "").lower().replace(" ", "_")
            description = entity.get("description")
            new_technologies.append((name, cat_str, description))
            result.changes.append(
                SyncChange(
                    change_type="added",
                    view_name=view_name,
                    entity_name=name,
                    detail=f"New {view_name.replace('_view', '')} entity",
                )
            )

    repo = KnowledgeRepository(session=session)
    name_to_item_id: dict[str, uuid.UUID] = {}

    for name, cat_str, description in new_technologies:
        try:
            category = KnowledgeCategory(cat_str)
        except ValueError:
            result.warnings.append(
                f"Unknown category '{cat_str}' for '{name}'; using TECHNOLOGY."
            )
            category = KnowledgeCategory.TECHNOLOGY

        existing = await _find_item_by_title(session, name)
        if existing:
            name_to_item_id[name.lower()] = existing.id
            result.warnings.append(f"'{name}' already exists; skipped.")
            continue

        transition = await create_knowledge_item(
            repo=repo,
            title=name,
            knowledge_category=category,
            description=description,
        )
        if transition.success and transition.item:
            name_to_item_id[name.lower()] = transition.item.id
            result.knowledge_items_created += 1

    cur_dep_raw = cur_views.get("dependency_view")
    prev_dep_raw = prev_views.get("dependency_view")

    if cur_dep_raw:
        try:
            cur_deps = json.loads(cur_dep_raw)
            if isinstance(cur_deps, list):
                prev_deps = json.loads(prev_dep_raw) if prev_dep_raw else []
                if not isinstance(prev_deps, list):
                    prev_deps = []
                prev_dep_set = {
                    (
                        d.get("source_entity") or d.get("source", ""),
                        d.get("target_entity") or d.get("target", ""),
                    )
                    for d in prev_deps
                    if d
                }
                for dep in cur_deps:
                    source_name = dep.get("source_entity") or dep.get("source", "")
                    target_name = dep.get("target_entity") or dep.get("target", "")
                    if not source_name or not target_name:
                        continue
                    if (source_name, target_name) in prev_dep_set:
                        continue
                    source_id = name_to_item_id.get(source_name.lower())
                    target_id = name_to_item_id.get(target_name.lower())
                    if not source_id:
                        source_id = await _find_item_id_by_title(session, source_name)
                    if not target_id:
                        target_id = await _find_item_id_by_title(session, target_name)
                    if source_id and target_id:
                        rel_data = RelationshipCreate(
                            source_knowledge_item_id=source_id,
                            target_knowledge_item_id=target_id,
                            relationship_type=_resolve_relationship_type(
                                dep.get("dependency_type", "depends_on")
                            ),
                        )
                        rel_result = await create_relationship(session, rel_data)
                        if rel_result:
                            result.relationships_created += 1
                            result.changes.append(
                                SyncChange(
                                    change_type="added",
                                    view_name="dependency_view",
                                    entity_name=f"{source_name} -> {target_name}",
                                    detail="New dependency relationship",
                                )
                            )
                        else:
                            result.warnings.append(
                                f"Failed to create relationship "
                                f"'{source_name}' -> '{target_name}'."
                            )
        except (json.JSONDecodeError, TypeError) as e:
            result.errors.append(f"Failed to parse dependency_view: {e}")

    result.success = len(result.errors) == 0
    result.completed_at = datetime.now(timezone.utc)
    return result


async def _get_versions(
    session: AsyncSession,
    context_id: uuid.UUID,
) -> list[ContextVersion]:
    stmt = (
        select(ContextVersion)
        .where(ContextVersion.context_id == context_id)
        .order_by(ContextVersion.version_number)
    )
    rows = await session.execute(stmt)
    return list(rows.scalars().all())


async def _get_version_by_number(
    session: AsyncSession,
    context_id: uuid.UUID,
    version_number: int,
) -> ContextVersion | None:
    stmt = select(ContextVersion).where(
        ContextVersion.context_id == context_id,
        ContextVersion.version_number == version_number,
    )
    rows = await session.execute(stmt)
    return rows.scalar_one_or_none()


async def _find_item_by_title(
    session: AsyncSession,
    title: str,
) -> KnowledgeItem | None:
    stmt = select(KnowledgeItem).where(KnowledgeItem.title == title)
    rows = await session.execute(stmt)
    return rows.scalar_one_or_none()


async def _find_item_id_by_title(
    session: AsyncSession,
    title: str,
) -> uuid.UUID | None:
    item = await _find_item_by_title(session, title)
    return item.id if item else None


def _resolve_relationship_type(raw: str) -> RelationshipType:
    cleaned = raw.strip().lower().replace(" ", "_")
    for rt in RelationshipType:
        if rt.value == cleaned:
            return rt
    return RelationshipType.DEPENDS_ON
