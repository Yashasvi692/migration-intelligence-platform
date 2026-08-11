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
from migration_intelligence.schemas.knowledge import KnowledgeItemUpdate
from migration_intelligence.schemas.query import (
    KnowledgeQueryParams,
)
from migration_intelligence.services.knowledge import (
    create_knowledge_item,
    transition_lifecycle_stage,
)
from migration_intelligence.services.query import (
    query_knowledge,
    search_knowledge,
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


async def _seed_data(db_session):
    repo = KnowledgeRepository(db_session)
    r1 = await create_knowledge_item(
        repo,
        title="Tech Guide",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    await repo.update(
        r1.item.id,
        KnowledgeItemUpdate(
            description="A technology guide",
            confidence_score=0.9,
        ),
    )
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.VALIDATED)
    await db_session.flush()
    meta1 = KnowledgeMetadata(
        knowledge_item_id=r1.item.id,
        tags="python,web",
        authoring_source="team-a",
        owner="alice",
        applicable_technologies="python,django",
    )
    db_session.add(meta1)
    await db_session.flush()

    r2 = await create_knowledge_item(
        repo,
        title="Migration Pattern",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    await repo.update(
        r2.item.id,
        KnowledgeItemUpdate(
            description="Common migration patterns",
            confidence_score=0.7,
        ),
    )
    await transition_lifecycle_stage(repo, r2.item.id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, r2.item.id, LifecycleStage.VALIDATED)
    await db_session.flush()
    meta2 = KnowledgeMetadata(
        knowledge_item_id=r2.item.id,
        tags="patterns,migration",
        authoring_source="team-b",
        owner="bob",
        applicable_technologies="java,spring",
    )
    db_session.add(meta2)

    r3 = await create_knowledge_item(
        repo,
        title="Risk Note",
        knowledge_category=KnowledgeCategory.RISK,
    )
    await repo.update(
        r3.item.id,
        KnowledgeItemUpdate(
            description="Risky migration aspects",
            confidence_score=0.3,
        ),
    )
    await db_session.flush()
    meta3 = KnowledgeMetadata(
        knowledge_item_id=r3.item.id,
        tags="risk,security",
        authoring_source="team-a",
        owner="alice",
    )
    db_session.add(meta3)

    await db_session.commit()
    return {"tech": r1.item, "migration": r2.item, "risk": r3.item}


class TestQueryKnowledge:
    async def test_query_all_items(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams()
        result = await query_knowledge(db_session, params)
        assert result.total >= 3
        assert len(result.items) >= 3

    async def test_filter_by_category(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(
            knowledge_category=[KnowledgeCategory.TECHNOLOGY],
        )
        result = await query_knowledge(db_session, params)
        assert result.total >= 1
        assert all(
            i.knowledge_category == KnowledgeCategory.TECHNOLOGY for i in result.items
        )
        assert data["tech"].id in {i.id for i in result.items}

    async def test_filter_by_multiple_categories(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(
            knowledge_category=[KnowledgeCategory.TECHNOLOGY, KnowledgeCategory.RISK],
        )
        result = await query_knowledge(db_session, params)
        assert result.total >= 2
        ids = {i.id for i in result.items}
        assert data["tech"].id in ids
        assert data["risk"].id in ids

    async def test_filter_by_lifecycle(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(
            lifecycle_stage=[LifecycleStage.VALIDATED],
        )
        result = await query_knowledge(db_session, params)
        assert result.total >= 2
        assert all(i.lifecycle_stage == LifecycleStage.VALIDATED for i in result.items)

    async def test_filter_by_validation_status(self, db_session):
        await _seed_data(db_session)
        params = KnowledgeQueryParams(
            validation_status=[ValidationStatus.DRAFT],
        )
        result = await query_knowledge(db_session, params)
        assert result.total >= 2
        assert all(i.validation_status == ValidationStatus.DRAFT for i in result.items)

    async def test_filter_by_confidence_range(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(confidence_min=0.8)
        result = await query_knowledge(db_session, params)
        assert result.total >= 1
        assert data["tech"].id in {i.id for i in result.items}
        assert all(
            i.confidence_score is None or i.confidence_score >= 0.8
            for i in result.items
        )

    async def test_filter_by_authoring_source(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(authoring_source="team-a")
        result = await query_knowledge(db_session, params)
        assert result.total >= 2
        ids = {i.id for i in result.items}
        assert data["tech"].id in ids
        assert data["risk"].id in ids
        assert all(i.authoring_source == "team-a" for i in result.items)

    async def test_filter_by_owner(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(owner="bob")
        result = await query_knowledge(db_session, params)
        assert result.total >= 1
        assert all(i.owner == "bob" for i in result.items)
        assert data["migration"].id in {i.id for i in result.items}

    async def test_filter_by_tags(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(tags="python")
        result = await query_knowledge(db_session, params)
        assert result.total >= 1
        assert data["tech"].id in {i.id for i in result.items}

    async def test_filter_by_technologies(self, db_session):
        data = await _seed_data(db_session)
        params = KnowledgeQueryParams(applicable_technologies="django")
        result = await query_knowledge(db_session, params)
        assert result.total >= 1
        assert data["tech"].id in {i.id for i in result.items}

    async def test_pagination(self, db_session):
        await _seed_data(db_session)
        params = KnowledgeQueryParams(offset=0, limit=1)
        result = await query_knowledge(db_session, params)
        assert len(result.items) == 1
        assert result.offset == 0
        assert result.limit == 1

    async def test_second_page(self, db_session):
        await _seed_data(db_session)
        p1 = KnowledgeQueryParams(offset=0, limit=1)
        r1 = await query_knowledge(db_session, p1)
        p2 = KnowledgeQueryParams(offset=1, limit=1)
        r2 = await query_knowledge(db_session, p2)
        assert r1.total >= 3
        assert r2.total >= 3
        assert r1.items[0].id != r2.items[0].id

    async def test_filter_by_related_item(self, db_session):
        data = await _seed_data(db_session)
        rel = KnowledgeRelationship(
            source_knowledge_item_id=data["tech"].id,
            target_knowledge_item_id=data["migration"].id,
            relationship_type=RelationshipType.RELATED_TO,
        )
        db_session.add(rel)
        await db_session.commit()

        params = KnowledgeQueryParams(related_to_item_id=data["tech"].id)
        result = await query_knowledge(db_session, params)
        assert data["migration"].id in {i.id for i in result.items}

    async def test_no_results(self, db_session):
        params = KnowledgeQueryParams(
            knowledge_category=[KnowledgeCategory.MIGRATION],
        )
        result = await query_knowledge(db_session, params)
        assert result.total == 0
        assert len(result.items) == 0


class TestSearchKnowledge:
    async def test_search_by_text(self, db_session):
        data = await _seed_data(db_session)
        result = await search_knowledge(db_session, "Tech")
        assert result.total >= 1
        assert data["tech"].id in {i.id for i in result.items}

    async def test_search_no_results(self, db_session):
        result = await search_knowledge(db_session, "zzzznonexistent")
        assert result.total == 0

    async def test_search_with_category_filter(self, db_session):
        data = await _seed_data(db_session)
        result = await search_knowledge(
            db_session,
            "Guide",
            category="technology",
        )
        assert result.total >= 1
        assert data["tech"].id in {i.id for i in result.items}

    async def test_search_with_lifecycle_filter(self, db_session):
        data = await _seed_data(db_session)
        result = await search_knowledge(
            db_session,
            "Guide",
            lifecycle_stage="validated",
        )
        assert result.total >= 1

    async def test_search_pagination(self, db_session):
        await _seed_data(db_session)
        result = await search_knowledge(db_session, "", offset=0, limit=1)
        assert len(result.items) <= 1
