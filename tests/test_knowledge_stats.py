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
)
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.services.knowledge import (
    create_knowledge_item,
    transition_lifecycle_stage,
)
from migration_intelligence.services.knowledge_stats import get_knowledge_statistics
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
        title="A",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, r1.item.id, LifecycleStage.VALIDATED)
    r2 = await create_knowledge_item(
        repo,
        title="B",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    await transition_lifecycle_stage(repo, r2.item.id, LifecycleStage.CAPTURED)
    await transition_lifecycle_stage(repo, r2.item.id, LifecycleStage.VALIDATED)
    r3 = await create_knowledge_item(
        repo,
        title="C",
        knowledge_category=KnowledgeCategory.RISK,
    )
    r4 = await create_knowledge_item(
        repo,
        title="D",
        knowledge_category=KnowledgeCategory.COMPATIBILITY,
    )
    r5 = await create_knowledge_item(
        repo,
        title="E",
        knowledge_category=KnowledgeCategory.OPERATIONAL,
    )
    r6 = await create_knowledge_item(
        repo,
        title="F",
        knowledge_category=KnowledgeCategory.BEST_PRACTICE,
    )
    await db_session.commit()
    return [r1.item, r2.item, r3.item, r4.item, r5.item, r6.item]


class TestKnowledgeStatistics:
    async def test_total_items(self, db_session):
        await _seed(db_session)
        stats = await get_knowledge_statistics(db_session)
        assert stats.total_items >= 6

    async def test_by_category_counts(self, db_session):
        await _seed(db_session)
        stats = await get_knowledge_statistics(db_session)
        cat_map = {c.category: c.count for c in stats.by_category}
        assert cat_map.get("technology", 0) >= 1
        assert cat_map.get("migration", 0) >= 1
        assert cat_map.get("risk", 0) >= 1
        assert cat_map.get("compatibility", 0) >= 1
        assert cat_map.get("operational", 0) >= 1
        assert cat_map.get("best_practice", 0) >= 1

    async def test_by_lifecycle_counts(self, db_session):
        await _seed(db_session)
        stats = await get_knowledge_statistics(db_session)
        lc_map = {l.lifecycle_stage: l.count for l in stats.by_lifecycle_stage}
        assert lc_map.get("observed", 0) >= 4
        assert lc_map.get("validated", 0) >= 2

    async def test_by_validation_counts(self, db_session):
        await _seed(db_session)
        stats = await get_knowledge_statistics(db_session)
        vs_map = {v.validation_status: v.count for v in stats.by_validation_status}
        assert vs_map.get("draft", 0) >= 4

    async def test_published_and_active_counts(self, db_session):
        await _seed(db_session)
        stats = await get_knowledge_statistics(db_session)
        assert stats.total_published == 0
        assert stats.total_active == 0
        assert stats.total_archived == 0
        assert stats.total_deleted == 0

    async def test_empty_database(self, db_session):
        stats = await get_knowledge_statistics(db_session)
        assert stats.total_items == 0
        assert stats.total_published == 0
        assert stats.total_active == 0
        assert stats.total_archived == 0
        assert stats.total_deleted == 0
        assert stats.by_category == []
        assert stats.by_lifecycle_stage == []
        assert stats.by_validation_status == []
