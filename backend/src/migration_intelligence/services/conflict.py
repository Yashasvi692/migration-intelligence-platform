import json
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.context import Context
from migration_intelligence.models.knowledge import KnowledgeItem
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.schemas.conflict import (
    Conflict,
    ConflictResolutionResult,
    ConflictType,
    ResolutionPolicy,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemUpdate


async def detect_conflicts(
    session: AsyncSession,
    context_id: uuid.UUID,
) -> list[Conflict]:
    context = await session.get(Context, context_id)
    if context is None:
        return []

    conflicts: list[Conflict] = []

    for view_name in (
        "technology_view",
        "version_view",
        "infrastructure_view",
        "architecture_view",
    ):
        raw = getattr(context, view_name, None)
        if not raw:
            continue
        try:
            entities = json.loads(raw)
            if not isinstance(entities, list):
                continue
        except (json.JSONDecodeError, TypeError):
            continue

        for entity in entities:
            name = entity.get("canonical_name") or entity.get("name", "")
            if not name:
                continue

            existing = await _find_item_by_title(session, name)
            if existing is None:
                continue

            incoming_cat_str = entity.get("category", "").lower().replace(" ", "_")
            existing_cat_str = (
                existing.knowledge_category.value if existing.knowledge_category else ""
            )

            if (
                incoming_cat_str
                and existing_cat_str
                and incoming_cat_str != existing_cat_str
            ):
                conflicts.append(
                    Conflict(
                        conflict_type=ConflictType.CATEGORY_MISMATCH,
                        source_title=name,
                        existing_item_id=existing.id,
                        existing_value=existing_cat_str,
                        incoming_value=incoming_cat_str,
                        detail=f"Existing category '{existing_cat_str}' differs from incoming '{incoming_cat_str}'",
                    )
                )

            incoming_desc = entity.get("description") or ""
            existing_desc = existing.description or ""
            if incoming_desc and existing_desc and incoming_desc != existing_desc:
                conflicts.append(
                    Conflict(
                        conflict_type=ConflictType.DESCRIPTION_CONFLICT,
                        source_title=name,
                        existing_item_id=existing.id,
                        existing_value=existing_desc[:100],
                        incoming_value=incoming_desc[:100],
                        detail="Descriptions differ",
                    )
                )

    raw_dep = context.dependency_view
    if raw_dep:
        try:
            deps = json.loads(raw_dep)
            if isinstance(deps, list):
                for dep in deps:
                    source_name = dep.get("source_entity") or dep.get("source", "")
                    target_name = dep.get("target_entity") or dep.get("target", "")
                    if not source_name or not target_name:
                        continue
                    existing_source = await _find_item_by_title(session, source_name)
                    existing_target = await _find_item_by_title(session, target_name)
                    if existing_source and existing_target:
                        conflicts.append(
                            Conflict(
                                conflict_type=ConflictType.DUPLICATE_TITLE,
                                source_title=f"{source_name} -> {target_name}",
                                existing_item_id=existing_source.id,
                                detail="Dependency endpoints already exist as knowledge items",
                            )
                        )
        except (json.JSONDecodeError, TypeError):
            pass

    return _deduplicate_conflicts(conflicts)


async def resolve_conflicts(
    session: AsyncSession,
    context_id: uuid.UUID,
    policy: ResolutionPolicy = ResolutionPolicy.SKIP,
) -> ConflictResolutionResult:
    conflicts = await detect_conflicts(session, context_id)
    result = ConflictResolutionResult(
        context_id=context_id,
        conflicts=conflicts,
        resolved=0,
        skipped=0,
        errors=[],
    )

    if policy == ResolutionPolicy.SKIP:
        result.skipped = len(conflicts)
        return result

    repo = KnowledgeRepository(session=session)

    for c in conflicts:
        try:
            if policy == ResolutionPolicy.KEEP_EXISTING:
                result.resolved += 1
            elif policy == ResolutionPolicy.OVERWRITE:
                update = KnowledgeItemUpdate()
                if (
                    c.conflict_type == ConflictType.CATEGORY_MISMATCH
                    and c.incoming_value
                ):
                    from migration_intelligence.models.knowledge import (
                        KnowledgeCategory,
                    )

                    try:
                        cat = KnowledgeCategory(c.incoming_value)
                        update.knowledge_category = cat
                    except ValueError:
                        result.errors.append(
                            f"Invalid category '{c.incoming_value}' for '{c.source_title}'"
                        )
                        continue
                if (
                    c.conflict_type == ConflictType.DESCRIPTION_CONFLICT
                    and c.incoming_value
                ):
                    update.description = c.incoming_value
                if update.model_dump(exclude_unset=True):
                    await repo.update(c.existing_item_id, update)
                    result.resolved += 1
                else:
                    result.skipped += 1
        except Exception as e:
            result.errors.append(
                f"Failed to resolve conflict for '{c.source_title}': {e}"
            )
            result.skipped += 1

    return result


async def _find_item_by_title(
    session: AsyncSession,
    title: str,
) -> KnowledgeItem | None:
    stmt = select(KnowledgeItem).where(KnowledgeItem.title == title)
    rows = await session.execute(stmt)
    return rows.scalar_one_or_none()


def _deduplicate_conflicts(conflicts: list[Conflict]) -> list[Conflict]:
    seen: set[tuple[str, str, str | None]] = set()
    deduped: list[Conflict] = []
    for c in conflicts:
        key = (c.conflict_type.value, c.source_title, str(c.existing_item_id))
        if key not in seen:
            seen.add(key)
            deduped.append(c)
    return deduped
