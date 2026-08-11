import uuid

import pytest
from migration_intelligence.models.evidence import EvidenceRecord
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeEmbedding,
    KnowledgeItem,
    KnowledgeMetadata,
    KnowledgeRelationship,
    KnowledgeSearchIndex,
    KnowledgeVersion,
    LifecycleStage,
    RelationshipType,
    ValidationStatus,
)
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.services.knowledge import (
    archive_knowledge_item,
    create_knowledge_item,
    delete_knowledge_item,
    deprecate_knowledge_item,
    list_active_knowledge,
    list_archived_knowledge,
    list_deleted_knowledge,
    list_deprecated_knowledge,
    publish_knowledge_item,
    reactivate_knowledge_item,
    transition_lifecycle_stage,
    update_validation_status,
)
from sqlalchemy import delete


@pytest.fixture(autouse=True)
async def clean_db(db_session):
    await db_session.execute(delete(KnowledgeSearchIndex))
    await db_session.execute(delete(KnowledgeEmbedding))
    await db_session.execute(delete(KnowledgeVersion))
    await db_session.execute(delete(KnowledgeRelationship))
    await db_session.execute(delete(KnowledgeMetadata))
    await db_session.execute(delete(EvidenceRecord))
    await db_session.execute(delete(KnowledgeItem))
    await db_session.commit()


async def _make_publishable(db_session, item_id):
    repo = KnowledgeRepository(db_session)
    item = await repo.get(item_id)
    from migration_intelligence.schemas.knowledge import KnowledgeItemUpdate

    await repo.update(
        item_id,
        KnowledgeItemUpdate(
            description="test description",
            confidence_score=0.8,
        ),
    )

    record = EvidenceRecord(
        knowledge_item_id=item_id,
        source_type="test",
        source_identifier="TEST-001",
        source_title="Test Evidence",
    )
    db_session.add(record)
    await db_session.flush()

    meta = KnowledgeMetadata(
        knowledge_item_id=item_id,
        authoring_source="test",
        tags="test",
    )
    db_session.add(meta)
    await db_session.flush()

    other = await create_knowledge_item(
        KnowledgeRepository(db_session),
        title="Other",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    rel = KnowledgeRelationship(
        source_knowledge_item_id=item_id,
        target_knowledge_item_id=other.item.id,
        relationship_type=RelationshipType.RELATED_TO,
    )
    db_session.add(rel)
    await db_session.flush()
    await db_session.commit()


@pytest.mark.asyncio
async def test_create_knowledge_starts_in_observed(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Test Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    assert result.success is True
    assert result.item is not None
    assert result.item.lifecycle_stage == LifecycleStage.OBSERVED
    assert result.item.validation_status == ValidationStatus.DRAFT
    assert result.item.version == "1.0"


@pytest.mark.asyncio
async def test_publish_requires_validated_status(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Publish Test",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    assert result.success is True
    item_id = result.item.id

    pub_result = await publish_knowledge_item(repo, item_id)
    assert pub_result.success is False
    assert "validated" in pub_result.message


@pytest.mark.asyncio
async def test_full_lifecycle_publish_flow(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Full Lifecycle",
        knowledge_category=KnowledgeCategory.COMPATIBILITY,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)

    v_result = await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    assert v_result.success is True
    assert v_result.item.validation_status == ValidationStatus.VALIDATED

    await _make_publishable(db_session, item_id)
    p_result = await publish_knowledge_item(repo, item_id)
    assert p_result.success is True
    assert p_result.item.lifecycle_stage == LifecycleStage.PUBLISHED
    assert p_result.item.publication_date is not None


@pytest.mark.asyncio
async def test_transition_lifecycle_stage(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Transition Test",
        knowledge_category=KnowledgeCategory.RISK,
    )
    item_id = result.item.id

    t1 = await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    assert t1.success is True
    assert t1.item.lifecycle_stage == LifecycleStage.CAPTURED

    t2 = await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    assert t2.success is True
    assert t2.item.lifecycle_stage == LifecycleStage.VALIDATED


@pytest.mark.asyncio
async def test_invalid_transition_returns_error(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Invalid Transition",
        knowledge_category=KnowledgeCategory.OPERATIONAL,
    )
    item_id = result.item.id

    bad = await transition_lifecycle_stage(repo, item_id, LifecycleStage.PUBLISHED)
    assert bad.success is False
    assert "Cannot transition" in bad.message


@pytest.mark.asyncio
async def test_archive_from_superseded(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Archive Test",
        knowledge_category=KnowledgeCategory.BEST_PRACTICE,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, item_id)
    await publish_knowledge_item(repo, item_id)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.SUPERSEDED)

    arc = await archive_knowledge_item(repo, item_id)
    assert arc.success is True
    assert arc.item.lifecycle_stage == LifecycleStage.ARCHIVED


@pytest.mark.asyncio
async def test_unknown_item_returns_not_found(db_session):
    repo = KnowledgeRepository(db_session)
    fake_id = uuid.uuid4()
    result = await publish_knowledge_item(repo, fake_id)
    assert result.success is False
    assert "not found" in result.message


@pytest.mark.asyncio
async def test_deprecate_knowledge_item(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Deprecate Test",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, item_id)
    await publish_knowledge_item(repo, item_id)

    dep = await deprecate_knowledge_item(repo, item_id)
    assert dep.success is True
    assert dep.item.lifecycle_stage == LifecycleStage.SUPERSEDED


@pytest.mark.asyncio
async def test_reactivate_from_superseded(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Reactivate Test",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, item_id)
    await publish_knowledge_item(repo, item_id)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.SUPERSEDED)

    re = await reactivate_knowledge_item(repo, item_id)
    assert re.success is True
    assert re.item.lifecycle_stage == LifecycleStage.REFINED


@pytest.mark.asyncio
async def test_delete_from_archived(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Delete Test",
        knowledge_category=KnowledgeCategory.OPERATIONAL,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, item_id)
    await publish_knowledge_item(repo, item_id)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.SUPERSEDED)
    await archive_knowledge_item(repo, item_id)

    dl = await delete_knowledge_item(repo, item_id)
    assert dl.success is True
    assert dl.item.lifecycle_stage == LifecycleStage.DELETED


@pytest.mark.asyncio
async def test_cannot_delete_before_archive(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="Delete Blocked",
        knowledge_category=KnowledgeCategory.RISK,
    )
    item_id = result.item.id

    dl = await delete_knowledge_item(repo, item_id)
    assert dl.success is False
    assert "Cannot transition" in dl.message


@pytest.mark.asyncio
async def test_list_active_returns_only_active_items(db_session):
    repo = KnowledgeRepository(db_session)

    r1 = await create_knowledge_item(
        repo,
        title="Active",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, r1.item.id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, r1.item.id)
    await publish_knowledge_item(repo, r1.item.id)

    r2 = await create_knowledge_item(
        repo,
        title="Draft",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )

    active, total = await list_active_knowledge(repo)
    assert total >= 1
    active_ids = {a.id for a in active}
    assert r1.item.id in active_ids
    assert r2.item.id not in active_ids


@pytest.mark.asyncio
async def test_list_archived_knowledge(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="To Archive",
        knowledge_category=KnowledgeCategory.BEST_PRACTICE,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, item_id)
    await publish_knowledge_item(repo, item_id)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.SUPERSEDED)
    await archive_knowledge_item(repo, item_id)

    archived, total = await list_archived_knowledge(repo)
    assert total >= 1
    assert item_id in {a.id for a in archived}


@pytest.mark.asyncio
async def test_list_deprecated_knowledge(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="To Deprecate",
        knowledge_category=KnowledgeCategory.COMPATIBILITY,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, item_id)
    await publish_knowledge_item(repo, item_id)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.SUPERSEDED)

    deprecated, total = await list_deprecated_knowledge(repo)
    assert total >= 1
    assert item_id in {d.id for d in deprecated}


@pytest.mark.asyncio
async def test_list_deleted_knowledge(db_session):
    repo = KnowledgeRepository(db_session)
    result = await create_knowledge_item(
        repo,
        title="To Delete",
        knowledge_category=KnowledgeCategory.RISK,
    )
    item_id = result.item.id

    await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
    await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
    await _make_publishable(db_session, item_id)
    await publish_knowledge_item(repo, item_id)
    await transition_lifecycle_stage(repo, item_id, LifecycleStage.SUPERSEDED)
    await archive_knowledge_item(repo, item_id)
    await delete_knowledge_item(repo, item_id)

    deleted, total = await list_deleted_knowledge(repo)
    assert total >= 1
    assert item_id in {d.id for d in deleted}
