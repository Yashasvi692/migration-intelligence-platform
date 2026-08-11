import uuid

import pytest
import pytest_asyncio
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.schemas.metadata import MetadataCreate, MetadataUpdate
from migration_intelligence.services.metadata import (
    delete_metadata,
    get_metadata,
    search_by_label,
    search_by_tag,
    set_metadata,
    update_metadata,
)
from sqlalchemy import text


@pytest_asyncio.fixture(autouse=True)
async def clean_db(db_session):
    for table in (
        "knowledge_embedding",
        "knowledge_search_index",
        "knowledge_relationship",
        "knowledge_metadata",
        "knowledge_item",
    ):
        await db_session.execute(text(f"DELETE FROM {table}"))
    await db_session.commit()


@pytest.fixture
async def knowledge_item(db_session):
    data = KnowledgeItemCreate(
        title="Metadata Test Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.PUBLISHED,
        validation_status=ValidationStatus.VALIDATED,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


def _tag():
    return uuid.uuid4().hex[:12]


@pytest.mark.asyncio
async def test_set_metadata_creates_new(db_session, knowledge_item):
    data = MetadataCreate(
        tags=["python", "migration", "database"],
        labels={"severity": "high", "team": "platform"},
        authoring_source="Project Phoenix",
        owner="Platform Team",
        applicable_technologies=["Python", "PostgreSQL"],
        applicable_migration_domains=["cloud_migration"],
    )
    result = await set_metadata(db_session, knowledge_item.id, data)
    assert result is not None
    assert result.tags == ["python", "migration", "database"]
    assert result.labels == {"severity": "high", "team": "platform"}
    assert result.authoring_source == "Project Phoenix"
    assert result.owner == "Platform Team"
    assert result.applicable_technologies == ["Python", "PostgreSQL"]
    assert result.applicable_migration_domains == ["cloud_migration"]


@pytest.mark.asyncio
async def test_set_metadata_item_not_found(db_session):
    data = MetadataCreate(tags=["test"])
    result = await set_metadata(db_session, uuid.uuid4(), data)
    assert result is None


@pytest.mark.asyncio
async def test_set_metadata_updates_existing(db_session, knowledge_item):
    data1 = MetadataCreate(tags=["python"], labels={"env": "dev"})
    data2 = MetadataCreate(
        tags=["python", "fastapi"],
        labels={"env": "prod", "team": "backend"},
        owner="Backend Team",
    )
    first = await set_metadata(db_session, knowledge_item.id, data1)
    assert first is not None
    assert first.tags == ["python"]

    second = await set_metadata(db_session, knowledge_item.id, data2)
    assert second is not None
    assert second.tags == ["python", "fastapi"]
    assert second.labels == {"env": "prod", "team": "backend"}
    assert second.owner == "Backend Team"


@pytest.mark.asyncio
async def test_update_metadata_partial(db_session, knowledge_item):
    data = MetadataCreate(
        tags=["python"],
        labels={"env": "dev"},
        authoring_source="Original Source",
    )
    await set_metadata(db_session, knowledge_item.id, data)

    update = MetadataUpdate(tags=["python", "fastapi"])
    result = await update_metadata(db_session, knowledge_item.id, update)
    assert result is not None
    assert result.tags == ["python", "fastapi"]
    assert result.labels == {"env": "dev"}
    assert result.authoring_source == "Original Source"


@pytest.mark.asyncio
async def test_update_metadata_not_found(db_session):
    update = MetadataUpdate(tags=["test"])
    result = await update_metadata(db_session, uuid.uuid4(), update)
    assert result is None


@pytest.mark.asyncio
async def test_get_metadata(db_session, knowledge_item):
    data = MetadataCreate(
        tags=["python"],
        labels={"env": "test"},
        owner="Test Team",
    )
    await set_metadata(db_session, knowledge_item.id, data)

    result = await get_metadata(db_session, knowledge_item.id)
    assert result is not None
    assert result.tags == ["python"]
    assert result.labels == {"env": "test"}
    assert result.owner == "Test Team"


@pytest.mark.asyncio
async def test_get_metadata_not_found(db_session):
    result = await get_metadata(db_session, uuid.uuid4())
    assert result is None


@pytest.mark.asyncio
async def test_delete_metadata(db_session, knowledge_item):
    data = MetadataCreate(tags=["python"])
    await set_metadata(db_session, knowledge_item.id, data)

    deleted = await delete_metadata(db_session, knowledge_item.id)
    assert deleted is True

    result = await get_metadata(db_session, knowledge_item.id)
    assert result is None


@pytest.mark.asyncio
async def test_delete_metadata_not_found(db_session):
    result = await delete_metadata(db_session, uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_search_by_tag(db_session):
    tag_a = _tag()
    tag_b = _tag()
    tag_c = _tag()

    data1 = KnowledgeItemCreate(
        title="Item A",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    data2 = KnowledgeItemCreate(
        title="Item B",
        knowledge_category=KnowledgeCategory.MIGRATION,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    data3 = KnowledgeItemCreate(
        title="Item C",
        knowledge_category=KnowledgeCategory.RISK,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item1 = KnowledgeItem(**data1.model_dump())
    item2 = KnowledgeItem(**data2.model_dump())
    item3 = KnowledgeItem(**data3.model_dump())
    db_session.add_all([item1, item2, item3])
    await db_session.commit()
    for item in (item1, item2, item3):
        await db_session.refresh(item)

    await set_metadata(db_session, item1.id, MetadataCreate(tags=[tag_a, tag_b]))
    await set_metadata(db_session, item2.id, MetadataCreate(tags=[tag_a, tag_c]))
    await set_metadata(db_session, item3.id, MetadataCreate(tags=[tag_c]))

    result = await search_by_tag(db_session, tag_a)
    assert result.count == 2
    assert item1.id in result.knowledge_item_ids
    assert item2.id in result.knowledge_item_ids
    assert item3.id not in result.knowledge_item_ids


@pytest.mark.asyncio
async def test_search_by_tag_no_match(db_session):
    result = await search_by_tag(db_session, _tag())
    assert result.count == 0


@pytest.mark.asyncio
async def test_search_by_label(db_session, knowledge_item):
    tag = _tag()
    await set_metadata(
        db_session,
        knowledge_item.id,
        MetadataCreate(labels={tag: "production", "team": "platform"}),
    )

    result = await search_by_label(db_session, tag, "production")
    assert result.count == 1
    assert knowledge_item.id in result.knowledge_item_ids


@pytest.mark.asyncio
async def test_search_by_label_key_only(db_session, knowledge_item):
    tag = _tag()
    await set_metadata(
        db_session,
        knowledge_item.id,
        MetadataCreate(labels={tag: "production"}),
    )

    result = await search_by_label(db_session, tag)
    assert result.count == 1


@pytest.mark.asyncio
async def test_search_by_label_no_match(db_session):
    result = await search_by_label(db_session, _tag(), "value")
    assert result.count == 0


@pytest.mark.asyncio
async def test_metadata_defaults(db_session, knowledge_item):
    data = MetadataCreate()
    result = await set_metadata(db_session, knowledge_item.id, data)
    assert result is not None
    assert result.tags == []
    assert result.labels == {}
    assert result.authoring_source is None
    assert result.owner is None
    assert result.applicable_technologies == []
    assert result.applicable_migration_domains == []


@pytest.mark.asyncio
async def test_metadata_searchable_by_multiple_tags(db_session, knowledge_item):
    tag_a = _tag()
    tag_b = _tag()

    await set_metadata(
        db_session,
        knowledge_item.id,
        MetadataCreate(tags=[tag_a, tag_b, "migration"]),
    )

    result_a = await search_by_tag(db_session, tag_a)
    assert result_a.count == 1

    result_b = await search_by_tag(db_session, tag_b)
    assert result_b.count == 1

    result_c = await search_by_tag(db_session, _tag())
    assert result_c.count == 0
