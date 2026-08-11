import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.context import Context
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    RelationshipType,
)
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.schemas.context_import import (
    ContextImportResult,
    ImportedItem,
    ImportedRelationship,
    ImportValidationResult,
    ViewValidation,
)
from migration_intelligence.schemas.relationship import RelationshipCreate
from migration_intelligence.services.knowledge import create_knowledge_item
from migration_intelligence.services.relationships import create_relationship

_IMPORTABLE_VIEWS = frozenset(
    {
        "technology_view",
        "version_view",
        "dependency_view",
        "configuration_view",
        "infrastructure_view",
        "architecture_view",
    }
)


async def validate_context_for_import(
    session: AsyncSession,
    context_id: uuid.UUID,
) -> ImportValidationResult:
    context = await session.get(Context, context_id)
    if context is None:
        return ImportValidationResult(
            context_id=context_id,
            is_valid=False,
            view_validations=[],
        )

    validations: list[ViewValidation] = []
    all_valid = True

    for view_name in _IMPORTABLE_VIEWS:
        raw = getattr(context, view_name, None)
        if not raw:
            validations.append(
                ViewValidation(
                    view_name=view_name,
                    has_content=False,
                    entity_count=0,
                    is_parsable=True,
                )
            )
            continue

        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                entity_count = len(parsed)
            elif isinstance(parsed, dict):
                entity_count = len(parsed)
            else:
                entity_count = 0
            validations.append(
                ViewValidation(
                    view_name=view_name,
                    has_content=True,
                    entity_count=entity_count,
                    is_parsable=True,
                )
            )
        except (json.JSONDecodeError, TypeError) as e:
            all_valid = False
            validations.append(
                ViewValidation(
                    view_name=view_name,
                    has_content=True,
                    entity_count=0,
                    is_parsable=False,
                    error=str(e),
                )
            )

    return ImportValidationResult(
        context_id=context_id,
        is_valid=all_valid,
        view_validations=validations,
    )


async def import_context(
    session: AsyncSession,
    context_id: uuid.UUID,
) -> ContextImportResult:
    started_at = datetime.now(timezone.utc)
    result = ContextImportResult(
        context_id=context_id,
        success=False,
        knowledge_items_created=[],
        relationships_created=[],
        errors=[],
        warnings=[],
        started_at=started_at,
    )

    context = await session.get(Context, context_id)
    if context is None:
        result.errors.append(f"Context {context_id} not found.")
        result.completed_at = datetime.now(timezone.utc)
        return result

    validation = await validate_context_for_import(session, context_id)
    if not validation.is_valid:
        for v in validation.view_validations:
            if v.error:
                result.errors.append(f"{v.view_name}: {v.error}")
        result.completed_at = datetime.now(timezone.utc)
        return result

    repo = KnowledgeRepository(session=session)

    name_to_item_id: dict[str, uuid.UUID] = {}

    raw_tech = context.technology_view
    if raw_tech:
        try:
            technologies = json.loads(raw_tech)
            if isinstance(technologies, list):
                for tech in technologies:
                    name = tech.get("canonical_name") or tech.get("name", "")
                    if not name:
                        continue
                    cat_str = tech.get("category", "").lower().replace(" ", "_")
                    try:
                        category = KnowledgeCategory(cat_str)
                    except ValueError:
                        result.warnings.append(
                            f"Unknown category '{cat_str}' for technology '{name}'; "
                            f"using TECHNOLOGY."
                        )
                        category = KnowledgeCategory.TECHNOLOGY

                    existing = await _find_item_by_title(session, name)
                    if existing:
                        name_to_item_id[name.lower()] = existing.id
                        result.warnings.append(
                            f"Technology '{name}' already exists as knowledge item "
                            f"{existing.id}; skipped."
                        )
                        continue

                    transition = await create_knowledge_item(
                        repo=repo,
                        title=name,
                        knowledge_category=category,
                        description=tech.get("description"),
                    )
                    if transition.success and transition.item:
                        name_to_item_id[name.lower()] = transition.item.id
                        result.knowledge_items_created.append(
                            ImportedItem(
                                knowledge_item_id=transition.item.id,
                                title=name,
                                source_view="technology_view",
                            )
                        )
        except (json.JSONDecodeError, TypeError) as e:
            result.errors.append(f"Failed to parse technology_view: {e}")

    raw_dep = context.dependency_view
    if raw_dep:
        try:
            dependencies = json.loads(raw_dep)
            if isinstance(dependencies, list):
                for dep in dependencies:
                    source_name = dep.get("source_entity") or dep.get("source", "")
                    target_name = dep.get("target_entity") or dep.get("target", "")
                    if not source_name or not target_name:
                        continue

                    source_id = name_to_item_id.get(source_name.lower())
                    target_id = name_to_item_id.get(target_name.lower())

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
                            result.relationships_created.append(
                                ImportedRelationship(
                                    source_item_id=source_id,
                                    target_item_id=target_id,
                                    relationship_type=rel_data.relationship_type.value,
                                )
                            )
                        else:
                            result.warnings.append(
                                f"Failed to create relationship "
                                f"'{source_name}' -> '{target_name}'."
                            )
                    elif source_name and not source_id:
                        result.warnings.append(
                            f"Dependency source '{source_name}' not found "
                            f"among imported technologies."
                        )
                    elif target_name and not target_id:
                        result.warnings.append(
                            f"Dependency target '{target_name}' not found "
                            f"among imported technologies."
                        )
        except (json.JSONDecodeError, TypeError) as e:
            result.errors.append(f"Failed to parse dependency_view: {e}")

    result.success = len(result.errors) == 0
    result.completed_at = datetime.now(timezone.utc)
    return result


async def _find_item_by_title(
    session: AsyncSession,
    title: str,
) -> KnowledgeItem | None:
    stmt = select(KnowledgeItem).where(KnowledgeItem.title == title)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


def _resolve_relationship_type(raw: str) -> RelationshipType:
    cleaned = raw.strip().lower().replace(" ", "_")
    for rt in RelationshipType:
        if rt.value == cleaned:
            return rt
    return RelationshipType.DEPENDS_ON
