import pytest
from migration_intelligence.models.knowledge import KnowledgeCategory
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemUpdate,
)
from migration_intelligence.services.storage import (
    KnowledgeStorage,
    SqlAlchemyKnowledgeStorage,
)


@pytest.mark.asyncio
async def test_repository_with_default_session_storage(db_session):
    repo = KnowledgeRepository(session=db_session)
    item = await repo.create(
        KnowledgeItemCreate(
            title="Session Default",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
    )
    assert item is not None
    fetched = await repo.get(item.id)
    assert fetched is not None
    assert fetched.title == "Session Default"


@pytest.mark.asyncio
async def test_repository_with_explicit_storage_adapter(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    repo = KnowledgeRepository(storage=storage)
    item = await repo.create(
        KnowledgeItemCreate(
            title="Explicit Storage",
            knowledge_category=KnowledgeCategory.MIGRATION,
        )
    )
    assert item is not None
    assert item.title == "Explicit Storage"


@pytest.mark.asyncio
async def test_storage_abstraction_create_and_get(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    item = await storage.create(
        KnowledgeItemCreate(
            title="Storage Test",
            knowledge_category=KnowledgeCategory.COMPATIBILITY,
        )
    )
    fetched = await storage.get(item.id)
    assert fetched is not None
    assert fetched.title == "Storage Test"


@pytest.mark.asyncio
async def test_storage_abstraction_update(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    item = await storage.create(
        KnowledgeItemCreate(
            title="Before Update",
            knowledge_category=KnowledgeCategory.OPERATIONAL,
        )
    )
    updated = await storage.update(
        item.id,
        KnowledgeItemUpdate(title="After Update"),
    )
    assert updated is not None
    assert updated.title == "After Update"


@pytest.mark.asyncio
async def test_storage_abstraction_search(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    cat = KnowledgeCategory.BEST_PRACTICE
    for i in range(3):
        await storage.create(
            KnowledgeItemCreate(
                title=f"Search Item {i}",
                knowledge_category=cat,
            )
        )
    items, total = await storage.search(filters={"knowledge_category": cat})
    assert total >= 3
    assert len(items) >= 1


@pytest.mark.asyncio
async def test_storage_abstraction_delete(db_session):
    storage = SqlAlchemyKnowledgeStorage(db_session)
    item = await storage.create(
        KnowledgeItemCreate(
            title="Delete Me",
            knowledge_category=KnowledgeCategory.RISK,
        )
    )
    deleted = await storage.delete(item.id)
    assert deleted is True

    fetched = await storage.get(item.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_storage_interface_is_abstract():
    assert hasattr(KnowledgeStorage, "create")
    assert hasattr(KnowledgeStorage, "get")
    assert hasattr(KnowledgeStorage, "update")
    assert hasattr(KnowledgeStorage, "delete")
    assert hasattr(KnowledgeStorage, "search")


@pytest.mark.asyncio
async def test_repository_no_args_raises():
    with pytest.raises(TypeError, match="requires session or storage"):
        KnowledgeRepository()
