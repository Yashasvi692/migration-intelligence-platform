import uuid

import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    KnowledgeRelationship,
    LifecycleStage,
    RelationshipType,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.schemas.relationship import RelationshipCreate
from migration_intelligence.services.relationships import (
    create_relationship,
    delete_relationship,
    find_path,
    get_item_relationships,
    get_relationship,
    traverse_graph,
)
from sqlalchemy import select


@pytest.fixture
async def two_items(db_session):
    data1 = KnowledgeItemCreate(
        title="Migration Pattern A",
        knowledge_category=KnowledgeCategory.MIGRATION,
        lifecycle_stage=LifecycleStage.PUBLISHED,
        validation_status=ValidationStatus.VALIDATED,
    )
    data2 = KnowledgeItemCreate(
        title="Compatibility Rule B",
        knowledge_category=KnowledgeCategory.COMPATIBILITY,
        lifecycle_stage=LifecycleStage.PUBLISHED,
        validation_status=ValidationStatus.VALIDATED,
    )
    item1 = KnowledgeItem(**data1.model_dump())
    item2 = KnowledgeItem(**data2.model_dump())
    db_session.add_all([item1, item2])
    await db_session.commit()
    await db_session.refresh(item1)
    await db_session.refresh(item2)
    return item1, item2


@pytest.fixture
async def chain_items(db_session):
    items = []
    for i in range(4):
        data = KnowledgeItemCreate(
            title=f"Item {i}",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            lifecycle_stage=LifecycleStage.PUBLISHED,
            validation_status=ValidationStatus.VALIDATED,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        items.append(item)
    await db_session.commit()
    for item in items:
        await db_session.refresh(item)

    for i in range(3):
        rel = KnowledgeRelationship(
            source_knowledge_item_id=items[i].id,
            target_knowledge_item_id=items[i + 1].id,
            relationship_type=RelationshipType.DEPENDS_ON,
        )
        db_session.add(rel)
    await db_session.commit()
    return items


@pytest.mark.asyncio
async def test_create_relationship(db_session, two_items):
    item1, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.SUPPORTS,
        confidence=0.85,
    )
    result = await create_relationship(db_session, data)
    assert result is not None
    assert result.source_knowledge_item_id == item1.id
    assert result.target_knowledge_item_id == item2.id
    assert result.relationship_type == RelationshipType.SUPPORTS
    assert result.confidence == 0.85


@pytest.mark.asyncio
async def test_create_relationship_invalid_source(db_session, two_items):
    _, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=uuid.uuid4(),
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.REFERENCES,
    )
    result = await create_relationship(db_session, data)
    assert result is None


@pytest.mark.asyncio
async def test_create_relationship_invalid_target(db_session, two_items):
    item1, _ = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=uuid.uuid4(),
        relationship_type=RelationshipType.REFERENCES,
    )
    result = await create_relationship(db_session, data)
    assert result is None


@pytest.mark.asyncio
async def test_get_relationship(db_session, two_items):
    item1, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.REFINES,
    )
    created = await create_relationship(db_session, data)

    fetched = await get_relationship(db_session, created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.relationship_type == RelationshipType.REFINES


@pytest.mark.asyncio
async def test_get_relationship_not_found(db_session):
    result = await get_relationship(db_session, uuid.uuid4())
    assert result is None


@pytest.mark.asyncio
async def test_delete_relationship(db_session, two_items):
    item1, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.CONFLICTS_WITH,
    )
    created = await create_relationship(db_session, data)

    deleted = await delete_relationship(db_session, created.id)
    assert deleted is True

    fetched = await get_relationship(db_session, created.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_delete_relationship_not_found(db_session):
    result = await delete_relationship(db_session, uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_get_item_relationships(db_session, two_items):
    item1, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.SUPPORTS,
    )
    await create_relationship(db_session, data)

    rels = await get_item_relationships(db_session, item1.id)
    assert len(rels) == 1
    assert rels[0].relationship_type == RelationshipType.SUPPORTS


@pytest.mark.asyncio
async def test_get_item_relationships_empty(db_session):
    rels = await get_item_relationships(db_session, uuid.uuid4())
    assert rels == []


@pytest.mark.asyncio
async def test_get_item_relationships_bidirectional(db_session, two_items):
    item1, item2 = two_items
    data1 = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.EXTENDS,
    )
    data2 = RelationshipCreate(
        source_knowledge_item_id=item2.id,
        target_knowledge_item_id=item1.id,
        relationship_type=RelationshipType.REFERENCES,
    )
    await create_relationship(db_session, data1)
    await create_relationship(db_session, data2)

    rels_item1 = await get_item_relationships(db_session, item1.id)
    assert len(rels_item1) == 2

    rels_item2 = await get_item_relationships(db_session, item2.id)
    assert len(rels_item2) == 2


@pytest.mark.asyncio
async def test_relationship_persistence(db_session, two_items):
    item1, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.SUPERSEDES,
    )
    created = await create_relationship(db_session, data)

    stmt = select(KnowledgeRelationship).where(KnowledgeRelationship.id == created.id)
    result = await db_session.execute(stmt)
    row = result.scalar_one_or_none()
    assert row is not None
    assert row.relationship_type == RelationshipType.SUPERSEDES


@pytest.mark.asyncio
async def test_traverse_graph_single_item(db_session, two_items):
    item1, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.DEPENDS_ON,
    )
    await create_relationship(db_session, data)

    result = await traverse_graph(db_session, item1.id, max_depth=3)
    assert result.start_item_id == item1.id
    assert result.total_nodes == 2
    assert len(result.edges) == 1
    assert result.edges[0].relationship_type == RelationshipType.DEPENDS_ON


@pytest.mark.asyncio
async def test_traverse_graph_depth_limit(db_session, chain_items):
    result = await traverse_graph(db_session, chain_items[0].id, max_depth=1)
    assert result.total_nodes == 2
    assert len(result.edges) >= 1


@pytest.mark.asyncio
async def test_traverse_graph_full(db_session, chain_items):
    result = await traverse_graph(db_session, chain_items[0].id, max_depth=5)
    assert result.total_nodes == 4
    assert len(result.edges) == 3


@pytest.mark.asyncio
async def test_traverse_graph_no_relationships(db_session, two_items):
    item1, _ = two_items
    result = await traverse_graph(db_session, item1.id)
    assert result.total_nodes == 1
    assert len(result.edges) == 0


@pytest.mark.asyncio
async def test_find_path_direct(db_session, two_items):
    item1, item2 = two_items
    data = RelationshipCreate(
        source_knowledge_item_id=item1.id,
        target_knowledge_item_id=item2.id,
        relationship_type=RelationshipType.APPLIES_TO,
    )
    await create_relationship(db_session, data)

    result = await find_path(db_session, item1.id, item2.id)
    assert result.found is True
    assert result.length == 1


@pytest.mark.asyncio
async def test_find_path_indirect(db_session, chain_items):
    result = await find_path(db_session, chain_items[0].id, chain_items[3].id)
    assert result.found is True
    assert result.length == 3


@pytest.mark.asyncio
async def test_find_path_no_path(db_session, two_items):
    item1, item2 = two_items
    result = await find_path(db_session, item1.id, item2.id)
    assert result.found is False
    assert result.length == 0


@pytest.mark.asyncio
async def test_find_path_same_item(db_session, two_items):
    item1, _ = two_items
    result = await find_path(db_session, item1.id, item1.id)
    assert result.found is True
    assert result.length == 0


@pytest.mark.asyncio
async def test_all_relationship_types_persisted(db_session, two_items):
    item1, item2 = two_items
    types = list(RelationshipType)
    for rt in types:
        data = RelationshipCreate(
            source_knowledge_item_id=item1.id,
            target_knowledge_item_id=item2.id,
            relationship_type=rt,
        )
        created = await create_relationship(db_session, data)
        assert created.relationship_type == rt
