import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, cast

from sqlalchemy import func, select

from migration_intelligence.models.evidence import EvidenceRecord
from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeMetadata,
    KnowledgeRelationship,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemUpdate,
    KnowledgeVersionResponse,
)
from migration_intelligence.services import search_index, semantic_index
from migration_intelligence.services.knowledge_validation import (
    validate_for_publication,
)


@dataclass
class LifecycleTransition:
    success: bool
    message: str
    item: KnowledgeItem | None = None
    warnings: list[str] = field(default_factory=list)


ALLOWED_TRANSITIONS: dict[LifecycleStage, set[LifecycleStage]] = {
    LifecycleStage.OBSERVED: {LifecycleStage.CAPTURED},
    LifecycleStage.CAPTURED: {LifecycleStage.VALIDATED, LifecycleStage.OBSERVED},
    LifecycleStage.VALIDATED: {LifecycleStage.PUBLISHED, LifecycleStage.CAPTURED},
    LifecycleStage.PUBLISHED: {
        LifecycleStage.REFERENCED,
        LifecycleStage.REFINED,
        LifecycleStage.SUPERSEDED,
    },
    LifecycleStage.REFERENCED: {LifecycleStage.REFINED},
    LifecycleStage.REFINED: {LifecycleStage.PUBLISHED, LifecycleStage.SUPERSEDED},
    LifecycleStage.SUPERSEDED: {LifecycleStage.ARCHIVED, LifecycleStage.REFINED},
    LifecycleStage.ARCHIVED: {LifecycleStage.DELETED},
    LifecycleStage.DELETED: set(),
}


ACTIVE_STAGES: frozenset[LifecycleStage] = frozenset(
    {
        LifecycleStage.PUBLISHED,
        LifecycleStage.REFERENCED,
        LifecycleStage.REFINED,
    }
)


def _get_session(repo):
    if hasattr(repo, "_storage"):
        return repo._storage.session
    return repo.session


async def _auto_index(repo, item_id, changed_fields=None):
    session = _get_session(repo)
    await search_index.incremental_update(session, item_id, changed_fields)
    await semantic_index.incremental_update(session, item_id, changed_fields)


PUBLISHABLE_STATUSES: frozenset[ValidationStatus] = frozenset(
    {
        ValidationStatus.VALIDATED,
    }
)


async def create_knowledge_item(
    repo: Any,
    title: str,
    knowledge_category: Any,
    *,
    description: str | None = None,
    evidence_ids: list[uuid.UUID] | None = None,
) -> LifecycleTransition:
    data = KnowledgeItemCreate(
        title=title,
        knowledge_category=knowledge_category,
        description=description,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
        version="1.0",
    )
    item = await repo.create(data)
    await _auto_index(repo, item.id)
    return LifecycleTransition(
        success=True,
        message=f"Knowledge item '{title}' created in OBSERVED stage.",
        item=item,
    )


async def publish_knowledge_item(
    repo: Any,
    item_id: uuid.UUID,
) -> LifecycleTransition:
    item = await repo.get(item_id)
    if item is None:
        return LifecycleTransition(
            success=False, message=f"Knowledge item {item_id} not found."
        )
    if item.validation_status not in PUBLISHABLE_STATUSES:
        return LifecycleTransition(
            success=False,
            message=(
                f"Cannot publish: validation status is "
                f"'{item.validation_status.value}', requires 'validated'."
            ),
        )

    session = _get_session(repo)
    evidence_count = await _count_evidence(session, item_id)
    relationship_count = await _count_relationships(session, item_id)
    meta = await _get_metadata(session, item_id)
    has_metadata = meta is not None
    authoring_source = meta.authoring_source if meta else None

    validation = validate_for_publication(
        item,
        evidence_count=evidence_count,
        relationship_count=relationship_count,
        has_metadata=has_metadata,
        authoring_source=authoring_source,
    )
    if not validation.is_valid:
        messages = [e["message"] for e in validation.errors]
        return LifecycleTransition(
            success=False,
            message=f"Validation failed: {'; '.join(messages)}",
        )

    return await transition_lifecycle_stage(repo, item_id, LifecycleStage.PUBLISHED)


async def archive_knowledge_item(
    repo: Any,
    item_id: uuid.UUID,
) -> LifecycleTransition:
    return await transition_lifecycle_stage(repo, item_id, LifecycleStage.ARCHIVED)


async def deprecate_knowledge_item(
    repo: Any,
    item_id: uuid.UUID,
) -> LifecycleTransition:
    return await transition_lifecycle_stage(repo, item_id, LifecycleStage.SUPERSEDED)


async def reactivate_knowledge_item(
    repo: Any,
    item_id: uuid.UUID,
) -> LifecycleTransition:
    return await transition_lifecycle_stage(repo, item_id, LifecycleStage.REFINED)


async def delete_knowledge_item(
    repo: Any,
    item_id: uuid.UUID,
) -> LifecycleTransition:
    return await transition_lifecycle_stage(repo, item_id, LifecycleStage.DELETED)


async def transition_lifecycle_stage(
    repo: Any,
    item_id: uuid.UUID,
    target_stage: LifecycleStage,
) -> LifecycleTransition:
    item = await repo.get(item_id)
    if item is None:
        return LifecycleTransition(
            success=False, message=f"Knowledge item {item_id} not found."
        )
    current = item.lifecycle_stage
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if target_stage not in allowed:
        return LifecycleTransition(
            success=False,
            message=(
                f"Cannot transition from '{current.value}' to '{target_stage.value}'."
            ),
        )
    update_data: dict = {"lifecycle_stage": target_stage}
    if target_stage == LifecycleStage.PUBLISHED:
        update_data["publication_date"] = datetime.now(timezone.utc)
    if target_stage == LifecycleStage.SUPERSEDED:
        update_data["deprecation_status"] = "superseded"
    update = KnowledgeItemUpdate(**update_data)
    updated = await repo.update(item_id, update)
    if updated is None:
        return LifecycleTransition(
            success=False, message=f"Failed to update knowledge item {item_id}."
        )
    await _auto_index(repo, item_id, changed_fields={"lifecycle_stage"})
    return LifecycleTransition(
        success=True,
        message=f"Transitioned from '{current.value}' to '{target_stage.value}'.",
        item=updated,
    )


async def update_validation_status(
    repo: Any,
    item_id: uuid.UUID,
    new_status: ValidationStatus,
) -> LifecycleTransition:
    item = await repo.get(item_id)
    if item is None:
        return LifecycleTransition(
            success=False, message=f"Knowledge item {item_id} not found."
        )
    update = KnowledgeItemUpdate(validation_status=new_status)
    updated = await repo.update(item_id, update)
    if updated is None:
        return LifecycleTransition(
            success=False, message=f"Failed to update validation status for {item_id}."
        )
    await _auto_index(repo, item_id, changed_fields={"validation_status"})
    return LifecycleTransition(
        success=True,
        message=f"Validation status updated to '{new_status.value}'.",
        item=updated,
    )


_VERSION_SNAPSHOT_FIELDS = frozenset(
    {
        "title",
        "knowledge_category",
        "description",
        "confidence_score",
        "validation_status",
        "lifecycle_stage",
        "publication_date",
        "deprecation_status",
    }
)


def _extract_version_snapshot(item: KnowledgeItem) -> dict:
    return {field: getattr(item, field) for field in _VERSION_SNAPSHOT_FIELDS}


async def create_knowledge_version(
    repo: Any,
    item_id: uuid.UUID,
    change_summary: str | None = None,
) -> LifecycleTransition:
    item = await repo.get(item_id)
    if item is None:
        return LifecycleTransition(
            success=False,
            message=f"Knowledge item {item_id} not found.",
        )
    snapshot = _extract_version_snapshot(item)
    latest = await repo.get_latest_version_number(item_id)
    version_number = latest + 1
    await repo.create_version(
        knowledge_item_id=item_id,
        version_number=version_number,
        snapshot=snapshot,
        change_summary=change_summary,
    )
    return LifecycleTransition(
        success=True,
        message=f"Version {version_number} created for knowledge item '{item.title}'.",
        item=item,
    )


async def get_knowledge_version_history(
    repo: Any,
    item_id: uuid.UUID,
) -> list[KnowledgeVersionResponse]:
    versions = await repo.get_version_history(item_id)
    return [KnowledgeVersionResponse.model_validate(v) for v in versions]


async def rollback_knowledge(
    repo: Any,
    item_id: uuid.UUID,
    version_number: int,
) -> LifecycleTransition:
    item = await repo.get(item_id)
    if item is None:
        return LifecycleTransition(
            success=False,
            message=f"Knowledge item {item_id} not found.",
        )
    if item.lifecycle_stage == LifecycleStage.PUBLISHED:
        return LifecycleTransition(
            success=False,
            message="Cannot rollback a published knowledge item.",
        )
    version = await repo.get_version(item_id, version_number)
    if version is None:
        return LifecycleTransition(
            success=False,
            message=f"Version {version_number} not found for knowledge item {item_id}.",
        )
    restore_data = _extract_version_snapshot(version)
    update = KnowledgeItemUpdate(**restore_data)
    updated = await repo.update(item_id, update)
    if updated is None:
        return LifecycleTransition(
            success=False,
            message=f"Failed to rollback knowledge item {item_id}.",
        )
    return LifecycleTransition(
        success=True,
        message=f"Rolled back to version {version_number}.",
        item=updated,
    )


async def list_active_knowledge(
    repo: Any,
    *,
    offset: int = 0,
    limit: int = 100,
) -> tuple[list[KnowledgeItem], int]:
    filters = {"lifecycle_stage_in": list(ACTIVE_STAGES)}
    return cast(
        tuple[list[KnowledgeItem], int],
        await repo.search(filters=filters, offset=offset, limit=limit),
    )


async def list_archived_knowledge(
    repo: Any,
    *,
    offset: int = 0,
    limit: int = 100,
) -> tuple[list[KnowledgeItem], int]:
    filters = {"lifecycle_stage": LifecycleStage.ARCHIVED}
    return cast(
        tuple[list[KnowledgeItem], int],
        await repo.search(filters=filters, offset=offset, limit=limit),
    )


async def list_deprecated_knowledge(
    repo: Any,
    *,
    offset: int = 0,
    limit: int = 100,
) -> tuple[list[KnowledgeItem], int]:
    filters = {"lifecycle_stage": LifecycleStage.SUPERSEDED}
    return cast(
        tuple[list[KnowledgeItem], int],
        await repo.search(filters=filters, offset=offset, limit=limit),
    )


async def list_deleted_knowledge(
    repo: Any,
    *,
    offset: int = 0,
    limit: int = 100,
) -> tuple[list[KnowledgeItem], int]:
    filters = {"lifecycle_stage": LifecycleStage.DELETED}
    return cast(
        tuple[list[KnowledgeItem], int],
        await repo.search(filters=filters, offset=offset, limit=limit),
    )


async def _count_evidence(session, knowledge_item_id: uuid.UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(EvidenceRecord)
        .where(EvidenceRecord.knowledge_item_id == knowledge_item_id)
    )
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _count_relationships(session, knowledge_item_id: uuid.UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(KnowledgeRelationship)
        .where(
            (KnowledgeRelationship.source_knowledge_item_id == knowledge_item_id)
            | (KnowledgeRelationship.target_knowledge_item_id == knowledge_item_id)
        )
    )
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _get_metadata(session, knowledge_item_id: uuid.UUID):
    stmt = select(KnowledgeMetadata).where(
        KnowledgeMetadata.knowledge_item_id == knowledge_item_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
