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
)
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.schemas.knowledge import KnowledgeItemUpdate
from migration_intelligence.services.knowledge import (
    create_knowledge_item,
    transition_lifecycle_stage,
)
from migration_intelligence.services.recommender import recommend_related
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


async def _seed(db_session):
    repo = KnowledgeRepository(db_session)
    r1 = await create_knowledge_item(
        repo,
        title="Python Migration",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    await repo.update(
        r1.item.id,
        KnowledgeItemUpdate(description="Migrating Python apps", confidence_score=0.8),
    )
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.VALIDATED)
    await db_session.flush()
    m1 = KnowledgeMetadata(
        knowledge_item_id=r1.item.id,
        tags='["python","migration"]',
        authoring_source="team-a",
    )
    db_session.add(m1)

    r2 = await create_knowledge_item(
        repo,
        title="Java Migration",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    await repo.update(
        r2.item.id,
        KnowledgeItemUpdate(description="Migrating Java apps", confidence_score=0.7),
    )
    await transition_lifecycle_stage(repo, r2.item.id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, r2.item.id, LifecycleStage.VALIDATED)
    await db_session.flush()
    m2 = KnowledgeMetadata(
        knowledge_item_id=r2.item.id,
        tags='["java","migration"]',
        authoring_source="team-a",
    )
    db_session.add(m2)

    r3 = await create_knowledge_item(
        repo,
        title="Security Risks",
        knowledge_category=KnowledgeCategory.RISK,
    )
    await repo.update(
        r3.item.id,
        KnowledgeItemUpdate(
            description="Security risks in migration", confidence_score=0.5
        ),
    )
    await db_session.flush()
    m3 = KnowledgeMetadata(
        knowledge_item_id=r3.item.id,
        tags='["security","risk"]',
        authoring_source="team-b",
    )
    db_session.add(m3)

    r4 = await create_knowledge_item(
        repo,
        title="Django Guide",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    await repo.update(
        r4.item.id, KnowledgeItemUpdate(description="Django framework guide")
    )
    await db_session.flush()
    m4 = KnowledgeMetadata(
        knowledge_item_id=r4.item.id,
        tags='["python","django"]',
        authoring_source="team-a",
    )
    db_session.add(m4)

    await db_session.commit()
    return r1.item, r2.item, r3.item, r4.item


class TestRecommendRelated:
    async def test_returns_recommendations_for_existing_item(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        result = await recommend_related(db_session, r1.id)
        assert result.source_item_id == r1.id
        assert result.source_title == "Python Migration"
        assert result.total > 0

    async def test_relationship_neighbors_are_recommended(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        rel = KnowledgeRelationship(
            source_knowledge_item_id=r1.id,
            target_knowledge_item_id=r4.id,
            relationship_type=RelationshipType.RELATED_TO,
        )
        db_session.add(rel)
        await db_session.commit()

        result = await recommend_related(db_session, r1.id)
        rec_ids = [r.knowledge_item_id for r in result.recommendations]
        assert r4.id in rec_ids

    async def test_same_category_items_are_recommended(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        result = await recommend_related(db_session, r1.id)
        rec_ids = [r.knowledge_item_id for r in result.recommendations]
        assert r2.id in rec_ids
        assert r3.id not in rec_ids

    async def test_same_author_source_recommended(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        result = await recommend_related(db_session, r1.id)
        rec_ids = [r.knowledge_item_id for r in result.recommendations]
        assert r4.id in rec_ids

    async def test_shared_tags_boost_recommendation(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        result = await recommend_related(db_session, r1.id)
        for rec in result.recommendations:
            if rec.knowledge_item_id == r2.id:
                assert "shared tags" in rec.reason or "same category" in rec.reason

    async def test_results_ordered_by_score(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        result = await recommend_related(db_session, r1.id)
        scores = [r.score for r in result.recommendations]
        assert scores == sorted(scores, reverse=True)

    async def test_excludes_superseded_items(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        repo = KnowledgeRepository(db_session)
        await transition_lifecycle_stage(repo, r2.id, LifecycleStage.CAPTURED)
        await transition_lifecycle_stage(repo, r2.id, LifecycleStage.VALIDATED)
        await db_session.flush()
        r2.lifecycle_stage = LifecycleStage.SUPERSEDED
        await db_session.commit()

        result = await recommend_related(db_session, r1.id)
        rec_ids = [r.knowledge_item_id for r in result.recommendations]
        assert r2.id not in rec_ids

    async def test_no_results_for_nonexistent_item(self, db_session):
        result = await recommend_related(db_session, uuid.uuid4())
        assert result.total == 0

    async def test_max_results_limit(self, db_session):
        await _seed(db_session)
        r_extra = await create_knowledge_item(
            KnowledgeRepository(db_session),
            title="Extra Migration",
            knowledge_category=KnowledgeCategory.MIGRATION,
        )
        await db_session.flush()
        m_extra = KnowledgeMetadata(
            knowledge_item_id=r_extra.item.id,
            tags="migration",
            authoring_source="team-a",
        )
        db_session.add(m_extra)
        await db_session.commit()

        result = await recommend_related(db_session, r_extra.item.id, max_results=1)
        assert len(result.recommendations) <= 1

    async def test_excludes_self_from_recommendations(self, db_session):
        r1, r2, r3, r4 = await _seed(db_session)
        result = await recommend_related(db_session, r1.id)
        rec_ids = [r.knowledge_item_id for r in result.recommendations]
        assert r1.id not in rec_ids
