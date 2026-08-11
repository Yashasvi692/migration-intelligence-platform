import uuid

import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeVersion,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemUpdate,
)
from migration_intelligence.services.knowledge import (
    create_knowledge_item,
    create_knowledge_version,
    get_knowledge_version_history,
    rollback_knowledge,
)
from migration_intelligence.services.storage import (
    SqlAlchemyKnowledgeStorage,
)
from sqlalchemy import select


@pytest.mark.asyncio
async def test_create_version_success(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    result = await create_knowledge_item(
        storage,
        "Version Test",
        KnowledgeCategory.TECHNOLOGY,
        description="Original description",
    )
    assert result.success is True
    item = result.item
    assert item is not None

    version = await create_knowledge_version(storage, item.id, "Initial version")
    assert version.success is True

    query = select(KnowledgeVersion).where(
        KnowledgeVersion.knowledge_item_id == item.id
    )
    rows = (await db_session.execute(query)).scalars().all()
    assert len(rows) == 1
    assert rows[0].version_number == 1
    assert rows[0].title == "Version Test"
    assert rows[0].description == "Original description"
    assert rows[0].change_summary == "Initial version"


@pytest.mark.asyncio
async def test_create_version_item_not_found(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    result = await create_knowledge_version(storage, uuid.uuid4(), "Should fail")
    assert result.success is False
    assert "not found" in result.message


@pytest.mark.asyncio
async def test_get_version_history_empty(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    history = await get_knowledge_version_history(storage, uuid.uuid4())
    assert history == []


@pytest.mark.asyncio
async def test_get_version_history_multiple(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    result = await create_knowledge_item(
        storage,
        "History Test",
        KnowledgeCategory.TECHNOLOGY,
        description="v1 desc",
    )
    item = result.item

    await create_knowledge_version(storage, item.id, "First version")
    await create_knowledge_version(storage, item.id, "Second version")
    await create_knowledge_version(storage, item.id, "Third version")

    history = await get_knowledge_version_history(storage, item.id)
    assert len(history) == 3
    assert history[0].version_number == 3
    assert history[0].change_summary == "Third version"
    assert history[1].version_number == 2
    assert history[2].version_number == 1


@pytest.mark.asyncio
async def test_rollback_success(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    data = KnowledgeItemCreate(
        title="Rollback Test",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Original",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
        version="1.0",
    )
    item = await storage.create(data)

    await create_knowledge_version(storage, item.id, "Original state")

    await storage.update(
        item.id,
        KnowledgeItemUpdate(description="Modified"),
    )
    await create_knowledge_version(storage, item.id, "After edit")

    updated = await storage.get(item.id)
    assert updated is not None
    assert updated.description == "Modified"

    rollback_result = await rollback_knowledge(storage, item.id, 1)
    assert rollback_result.success is True
    assert "Rolled back" in rollback_result.message

    restored = await storage.get(item.id)
    assert restored is not None
    assert restored.description == "Original"


@pytest.mark.asyncio
async def test_rollback_item_not_found(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    result = await rollback_knowledge(storage, uuid.uuid4(), 1)
    assert result.success is False
    assert "not found" in result.message


@pytest.mark.asyncio
async def test_rollback_version_not_found(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    data = KnowledgeItemCreate(
        title="Missing Version",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.CAPTURED,
        validation_status=ValidationStatus.DRAFT,
        version="1.0",
    )
    item = await storage.create(data)

    result = await rollback_knowledge(storage, item.id, 99)
    assert result.success is False
    assert "not found" in result.message


@pytest.mark.asyncio
async def test_rollback_published_item_denied(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    data = KnowledgeItemCreate(
        title="Published Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.PUBLISHED,
        validation_status=ValidationStatus.VALIDATED,
        publication_date=None,
        version="1.0",
    )
    item = await storage.create(data)
    await create_knowledge_version(storage, item.id, "Published state")

    result = await rollback_knowledge(storage, item.id, 1)
    assert result.success is False
    assert "Cannot rollback a published" in result.message


@pytest.mark.asyncio
async def test_concurrent_version_numbers(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    data1 = KnowledgeItemCreate(
        title="Item A",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
        version="1.0",
    )
    data2 = KnowledgeItemCreate(
        title="Item B",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
        version="1.0",
    )
    item_a = await storage.create(data1)
    item_b = await storage.create(data2)

    await create_knowledge_version(storage, item_a.id, "A v1")
    await create_knowledge_version(storage, item_b.id, "B v1")
    await create_knowledge_version(storage, item_a.id, "A v2")
    await create_knowledge_version(storage, item_b.id, "B v2")
    await create_knowledge_version(storage, item_a.id, "A v3")

    history_a = await get_knowledge_version_history(storage, item_a.id)
    history_b = await get_knowledge_version_history(storage, item_b.id)

    assert len(history_a) == 3
    assert len(history_b) == 2
    assert history_a[0].version_number == 3
    assert history_b[0].version_number == 2
