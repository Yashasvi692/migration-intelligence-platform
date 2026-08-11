import uuid

import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemUpdate,
)


@pytest.fixture
def tag() -> str:
    return uuid.uuid4().hex


@pytest.mark.asyncio
async def test_repository_create(db_session):
    repo = KnowledgeRepository(db_session)
    data = KnowledgeItemCreate(
        title="Test Knowledge",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    item = await repo.create(data)

    assert item.id is not None
    assert isinstance(item.id, uuid.UUID)
    assert item.title == "Test Knowledge"
    assert item.knowledge_category == KnowledgeCategory.MIGRATION
    assert item.validation_status == ValidationStatus.DRAFT
    assert item.version == "1.0"
    assert item.lifecycle_stage == LifecycleStage.OBSERVED


@pytest.mark.asyncio
async def test_repository_get(db_session):
    repo = KnowledgeRepository(db_session)
    data = KnowledgeItemCreate(
        title="Get Test",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    created = await repo.create(data)

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.title == "Get Test"


@pytest.mark.asyncio
async def test_repository_get_not_found(db_session):
    repo = KnowledgeRepository(db_session)
    fetched = await repo.get(uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_update(db_session):
    repo = KnowledgeRepository(db_session)
    data = KnowledgeItemCreate(
        title="Original",
        knowledge_category=KnowledgeCategory.COMPATIBILITY,
    )
    item = await repo.create(data)

    update = KnowledgeItemUpdate(
        title="Updated",
        lifecycle_stage=LifecycleStage.VALIDATED,
    )
    updated = await repo.update(item.id, update)

    assert updated is not None
    assert updated.title == "Updated"
    assert updated.lifecycle_stage == LifecycleStage.VALIDATED


@pytest.mark.asyncio
async def test_repository_update_not_found(db_session):
    repo = KnowledgeRepository(db_session)
    update = KnowledgeItemUpdate(title="NotFound")
    result = await repo.update(uuid.uuid4(), update)
    assert result is None


@pytest.mark.asyncio
async def test_repository_delete(db_session):
    repo = KnowledgeRepository(db_session)
    data = KnowledgeItemCreate(
        title="Delete Me",
        knowledge_category=KnowledgeCategory.RISK,
    )
    item = await repo.create(data)

    deleted = await repo.delete(item.id)
    assert deleted is True

    fetched = await repo.get(item.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_delete_not_found(db_session):
    repo = KnowledgeRepository(db_session)
    result = await repo.delete(uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_repository_search_with_filters(db_session, tag):
    repo = KnowledgeRepository(db_session)
    await repo.create(
        KnowledgeItemCreate(
            title=f"A_{tag}",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
    )
    await repo.create(
        KnowledgeItemCreate(
            title=f"B_{tag}",
            knowledge_category=KnowledgeCategory.MIGRATION,
        )
    )

    items, total = await repo.search(
        filters={"knowledge_category": KnowledgeCategory.TECHNOLOGY}
    )
    assert total >= 1
    assert any(i.title == f"A_{tag}" for i in items)


@pytest.mark.asyncio
async def test_repository_search_pagination(db_session, tag):
    repo = KnowledgeRepository(db_session)
    for i in range(5):
        await repo.create(
            KnowledgeItemCreate(
                title=f"K_{tag}_{i}",
                knowledge_category=KnowledgeCategory.BEST_PRACTICE,
            )
        )

    items, total = await repo.search(
        filters={"title": f"K_{tag}_0"},
        offset=0,
        limit=10,
    )
    assert total == 1
    assert len(items) == 1


@pytest.mark.asyncio
async def test_repository_search_filter_and_pagination(db_session, tag):
    repo = KnowledgeRepository(db_session)
    await repo.create(
        KnowledgeItemCreate(
            title=f"T1_{tag}",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
    )
    await repo.create(
        KnowledgeItemCreate(
            title=f"T2_{tag}",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
    )
    await repo.create(
        KnowledgeItemCreate(
            title=f"M1_{tag}",
            knowledge_category=KnowledgeCategory.MIGRATION,
        )
    )

    items, total = await repo.search(
        filters={"knowledge_category": KnowledgeCategory.TECHNOLOGY},
        offset=0,
        limit=10,
    )
    assert total >= 2


@pytest.mark.asyncio
async def test_repository_search_filter_no_match(db_session, tag):
    repo = KnowledgeRepository(db_session)

    items, total = await repo.search(filters={"title": f"no_match_{tag}"})
    assert total == 0
    assert items == []


@pytest.mark.asyncio
async def test_repository_transactional_consistency(db_session):
    repo = KnowledgeRepository(db_session)
    item_a = await repo.create(
        KnowledgeItemCreate(
            title="TX A",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
    )
    item_b = await repo.create(
        KnowledgeItemCreate(
            title="TX B",
            knowledge_category=KnowledgeCategory.MIGRATION,
        )
    )

    fetched_a = await repo.get(item_a.id)
    fetched_b = await repo.get(item_b.id)
    assert fetched_a is not None
    assert fetched_b is not None
    assert fetched_a.title == "TX A"
    assert fetched_b.title == "TX B"
