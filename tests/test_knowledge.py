import uuid

import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    LifecycleStage,
    ValidationStatus,
)


@pytest.mark.asyncio
async def test_knowledge_item_create_and_read(db_session):
    item = KnowledgeItem(
        title="Java 17 Migration Pattern",
        knowledge_category=KnowledgeCategory.MIGRATION,
        description="Recommended approach for migrating from Java 11 to Java 17",
        confidence_score=0.85,
        validation_status=ValidationStatus.VALIDATED,
        version="2.0",
        lifecycle_stage=LifecycleStage.PUBLISHED,
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    assert item.id is not None
    assert isinstance(item.id, uuid.UUID)
    assert item.title == "Java 17 Migration Pattern"
    assert item.knowledge_category == KnowledgeCategory.MIGRATION
    assert (
        item.description == "Recommended approach for migrating from Java 11 to Java 17"
    )
    assert item.confidence_score == 0.85
    assert item.validation_status == ValidationStatus.VALIDATED
    assert item.version == "2.0"
    assert item.lifecycle_stage == LifecycleStage.PUBLISHED
    assert item.created_at is not None
    assert item.updated_at is not None

    fetched = await db_session.get(KnowledgeItem, item.id)
    assert fetched is not None
    assert fetched.title == "Java 17 Migration Pattern"


@pytest.mark.asyncio
async def test_knowledge_item_defaults(db_session):
    item = KnowledgeItem(
        title="Default Values Test",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    assert isinstance(item.id, uuid.UUID)
    assert item.validation_status == ValidationStatus.DRAFT
    assert item.version == "1.0"
    assert item.lifecycle_stage == LifecycleStage.OBSERVED
    assert item.description is None
    assert item.confidence_score is None
    assert item.publication_date is None
    assert item.deprecation_status is None


@pytest.mark.asyncio
async def test_knowledge_item_update(db_session):
    item = KnowledgeItem(
        title="Initial Title",
        knowledge_category=KnowledgeCategory.COMPATIBILITY,
    )
    db_session.add(item)
    await db_session.commit()

    item.title = "Updated Title"
    item.validation_status = ValidationStatus.VALIDATED
    item.lifecycle_stage = LifecycleStage.PUBLISHED
    item.version = "2.0"
    await db_session.commit()
    await db_session.refresh(item)

    assert item.title == "Updated Title"
    assert item.validation_status == ValidationStatus.VALIDATED
    assert item.lifecycle_stage == LifecycleStage.PUBLISHED
    assert item.version == "2.0"


@pytest.mark.asyncio
async def test_knowledge_item_delete(db_session):
    item = KnowledgeItem(
        title="To Delete",
        knowledge_category=KnowledgeCategory.OPERATIONAL,
    )
    db_session.add(item)
    await db_session.commit()

    await db_session.delete(item)
    await db_session.commit()

    fetched = await db_session.get(KnowledgeItem, item.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_knowledge_item_all_categories(db_session):
    for category in KnowledgeCategory:
        item = KnowledgeItem(
            title=f"Category {category.value}",
            knowledge_category=category,
        )
        db_session.add(item)
    await db_session.commit()

    from sqlalchemy import select

    result = await db_session.execute(select(KnowledgeItem))
    items = result.scalars().all()
    categories = {i.knowledge_category for i in items if "Category" in i.title}
    assert categories == set(KnowledgeCategory)


@pytest.mark.asyncio
async def test_knowledge_item_all_validation_statuses(db_session):
    for status in ValidationStatus:
        item = KnowledgeItem(
            title=f"Status {status.value}",
            knowledge_category=KnowledgeCategory.RISK,
            validation_status=status,
        )
        db_session.add(item)
    await db_session.commit()

    from sqlalchemy import select

    result = await db_session.execute(select(KnowledgeItem))
    items = result.scalars().all()
    statuses = {i.validation_status for i in items if "Status" in i.title}
    assert statuses == set(ValidationStatus)


@pytest.mark.asyncio
async def test_knowledge_item_all_lifecycle_stages(db_session):
    for stage in LifecycleStage:
        item = KnowledgeItem(
            title=f"Stage {stage.value}",
            knowledge_category=KnowledgeCategory.BEST_PRACTICE,
            lifecycle_stage=stage,
        )
        db_session.add(item)
    await db_session.commit()

    from sqlalchemy import select

    result = await db_session.execute(select(KnowledgeItem))
    items = result.scalars().all()
    stages = {i.lifecycle_stage for i in items if "Stage" in i.title}
    assert stages == set(LifecycleStage)


@pytest.mark.asyncio
async def test_knowledge_item_serialization(db_session):
    item = KnowledgeItem(
        title="Serialize Test",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        confidence_score=0.95,
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    from migration_intelligence.schemas.knowledge import (
        KnowledgeItemResponse,
    )

    schema = KnowledgeItemResponse.model_validate(item)
    data = schema.model_dump()

    assert data["id"] == item.id
    assert data["title"] == "Serialize Test"
    assert data["knowledge_category"] == KnowledgeCategory.TECHNOLOGY
    assert data["confidence_score"] == 0.95
    assert data["validation_status"] == ValidationStatus.DRAFT
    assert data["version"] == "1.0"
    assert data["created_at"] == item.created_at
    assert data["updated_at"] == item.updated_at
