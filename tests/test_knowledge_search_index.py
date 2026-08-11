import uuid

import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    KnowledgeMetadata,
    KnowledgeSearchIndex,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.services import search_index
from migration_intelligence.services.knowledge import (
    create_knowledge_item,
    publish_knowledge_item,
    update_validation_status,
)
from sqlalchemy import select


@pytest.fixture
async def sample_item(db_session):
    data = KnowledgeItemCreate(
        title="Dependency Analysis",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Analysis of Java dependencies for migration",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.fixture
async def sample_metadata(db_session, sample_item):
    meta = KnowledgeMetadata(
        knowledge_item_id=sample_item.id,
        tags='["java", "dependency", "migration"]',
        labels='{"framework": "spring", "version": "5.3"}',
    )
    db_session.add(meta)
    await db_session.commit()
    await db_session.refresh(meta)
    return meta


class TestIndexItem:
    async def test_index_new_item(self, db_session, sample_item, sample_metadata):
        result = await search_index.index_item(db_session, sample_item.id)

        assert result.success is True
        assert result.knowledge_item_id == sample_item.id

        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == sample_item.id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None
        assert entry.title == "Dependency Analysis"
        assert "java" in entry.content_text
        assert "dependency" in entry.tags_text

    async def test_index_nonexistent_item(self, db_session):
        result = await search_index.index_item(db_session, uuid.uuid4())

        assert result.success is False
        assert "not found" in result.message

    async def test_reindex_existing_item(
        self, db_session, sample_item, sample_metadata
    ):
        await search_index.index_item(db_session, sample_item.id)
        result = await search_index.index_item(db_session, sample_item.id)

        assert result.success is True

        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == sample_item.id
        )
        entries = list((await db_session.execute(stmt)).scalars().all())
        assert len(entries) == 1

    async def test_index_item_without_metadata(self, db_session, sample_item):
        result = await search_index.index_item(db_session, sample_item.id)

        assert result.success is True
        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == sample_item.id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None


class TestReindexAll:
    async def test_reindex_all_items(self, db_session):
        data1 = KnowledgeItemCreate(
            title="Pattern A",
            knowledge_category=KnowledgeCategory.MIGRATION,
        )
        data2 = KnowledgeItemCreate(
            title="Pattern B",
            knowledge_category=KnowledgeCategory.COMPATIBILITY,
        )
        item1 = KnowledgeItem(**data1.model_dump())
        item2 = KnowledgeItem(**data2.model_dump())
        db_session.add_all([item1, item2])
        await db_session.commit()

        count = await search_index.reindex_all(db_session)

        assert count >= 2

    async def test_reindex_all_returns_count(self, db_session):
        count = await search_index.reindex_all(db_session)
        assert count >= 0


class TestSearch:
    async def test_search_empty_query_returns_all(self, db_session):
        data = KnowledgeItemCreate(
            title="Dependency Analysis",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await search_index.index_item(db_session, item.id)

        results = await search_index.search(db_session, "")

        assert results.total >= 1
        assert any(r.knowledge_item_id == item.id for r in results.results)

    async def test_search_finds_matching_items(self, db_session):
        data = KnowledgeItemCreate(
            title="Java Migration Guide",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            description="How to migrate Java applications",
            lifecycle_stage=LifecycleStage.PUBLISHED,
            validation_status=ValidationStatus.VALIDATED,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await search_index.index_item(db_session, item.id)

        results = await search_index.search(db_session, "Java")

        assert results.total >= 1
        assert any(r.title == "Java Migration Guide" for r in results.results)

    async def test_search_with_category_filter(self, db_session):

        async def _create_indexed_item(title, category):
            data = KnowledgeItemCreate(
                title=title,
                knowledge_category=category,
                lifecycle_stage=LifecycleStage.OBSERVED,
                validation_status=ValidationStatus.DRAFT,
            )
            item = KnowledgeItem(**data.model_dump())
            db_session.add(item)
            await db_session.commit()
            await search_index.index_item(db_session, item.id)

        await _create_indexed_item("Tech Item", KnowledgeCategory.TECHNOLOGY)
        await _create_indexed_item("Migration Item", KnowledgeCategory.MIGRATION)

        results = await search_index.search(db_session, "", category="migration")

        assert results.total >= 1
        assert any(r.title == "Migration Item" for r in results.results)

    async def test_search_with_category_no_match(self, db_session):
        data = KnowledgeItemCreate(
            title="Test Item",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await search_index.index_item(db_session, item.id)

        results = await search_index.search(db_session, "", category="infrastructure")

        assert results.total == 0

    async def test_search_with_lifecycle_stage_filter(self, db_session):
        data = KnowledgeItemCreate(
            title="Test Item",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            lifecycle_stage=LifecycleStage.OBSERVED,
            validation_status=ValidationStatus.DRAFT,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await search_index.index_item(db_session, item.id)

        results = await search_index.search(db_session, "", lifecycle_stage="observed")

        assert results.total >= 1

    async def test_search_with_validation_status_filter(self, db_session):
        data = KnowledgeItemCreate(
            title="Test Item",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            lifecycle_stage=LifecycleStage.OBSERVED,
            validation_status=ValidationStatus.DRAFT,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await search_index.index_item(db_session, item.id)

        results = await search_index.search(db_session, "", validation_status="draft")

        assert results.total >= 1

    async def test_search_pagination(self, db_session):
        for i in range(5):
            data = KnowledgeItemCreate(
                title=f"Item {i}",
                knowledge_category=KnowledgeCategory.TECHNOLOGY,
            )
            item = KnowledgeItem(**data.model_dump())
            db_session.add(item)
            await db_session.commit()
            await search_index.index_item(db_session, item.id)

        results = await search_index.search(db_session, "", offset=0, limit=2)

        assert results.offset == 0
        assert results.limit == 2
        assert len(results.results) == 2

        results_page2 = await search_index.search(db_session, "", offset=2, limit=2)

        assert len(results_page2.results) >= 1
        assert results.offset == 0
        assert results.limit == 2

    async def test_search_results_sorted_by_relevance(self, db_session):
        data1 = KnowledgeItemCreate(
            title="Java Migration Guide",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            description="Comprehensive guide for Java migration",
            lifecycle_stage=LifecycleStage.PUBLISHED,
            validation_status=ValidationStatus.VALIDATED,
        )
        data2 = KnowledgeItemCreate(
            title="Dependency Analysis Tool",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            description="Tool for analyzing Java dependencies",
            lifecycle_stage=LifecycleStage.OBSERVED,
            validation_status=ValidationStatus.DRAFT,
        )
        item1 = KnowledgeItem(**data1.model_dump())
        item2 = KnowledgeItem(**data2.model_dump())
        db_session.add_all([item1, item2])
        await db_session.commit()

        meta2 = KnowledgeMetadata(
            knowledge_item_id=item2.id,
            tags='["java", "dependency", "tool"]',
        )
        db_session.add(meta2)
        await db_session.commit()

        await search_index.index_item(db_session, item1.id)
        await search_index.index_item(db_session, item2.id)

        results = await search_index.search(db_session, "java")

        assert results.total >= 2
        scores = [r.score for r in results.results]
        assert scores == sorted(scores, reverse=True)

    async def test_search_no_results(self, db_session):
        results = await search_index.search(db_session, "nonexistentquery12345")

        assert results.total == 0
        assert results.results == []


class TestAutoIndexOnKnowledgeService:
    async def test_create_triggers_index(self, db_session):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)

        result = await create_knowledge_item(
            repo,
            "Auto-Indexed Item",
            KnowledgeCategory.TECHNOLOGY,
        )

        assert result.success is True
        assert result.item is not None

        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == result.item.id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None
        assert entry.title == "Auto-Indexed Item"

    async def test_publish_triggers_index(self, db_session):
        from migration_intelligence.models.evidence import EvidenceRecord
        from migration_intelligence.models.knowledge import (
            KnowledgeRelationship,
            RelationshipType,
        )
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )
        from migration_intelligence.schemas.knowledge import (
            KnowledgeItemUpdate,
        )
        from migration_intelligence.services.knowledge import (
            transition_lifecycle_stage,
        )

        repo = KnowledgeRepository(db_session)
        create_result = await create_knowledge_item(
            repo,
            "Publishable Item",
            KnowledgeCategory.TECHNOLOGY,
            description="A publishable item",
        )
        assert create_result.success is True
        item_id = create_result.item.id

        await repo.update(
            item_id,
            KnowledgeItemUpdate(confidence_score=0.85),
        )

        target = KnowledgeItem(
            title="Related Target",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
        db_session.add(target)
        await db_session.commit()
        await db_session.refresh(target)

        db_session.add(
            EvidenceRecord(
                source_type="documentation",
                source_identifier="DOC-001",
                source_title="Doc",
                knowledge_item_id=item_id,
            )
        )
        db_session.add(
            KnowledgeRelationship(
                source_knowledge_item_id=item_id,
                target_knowledge_item_id=target.id,
                relationship_type=RelationshipType.REFERENCES,
            )
        )
        db_session.add(
            KnowledgeMetadata(
                knowledge_item_id=item_id,
                tags='["test"]',
                labels='{"key": "val"}',
                authoring_source="Test Team",
            )
        )
        await db_session.commit()

        await update_validation_status(repo, item_id, ValidationStatus.VALIDATED)
        await transition_lifecycle_stage(repo, item_id, LifecycleStage.CAPTURED)
        await transition_lifecycle_stage(repo, item_id, LifecycleStage.VALIDATED)
        result = await publish_knowledge_item(repo, item_id)

        assert result.success is True
        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == item_id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None
        assert entry.lifecycle_stage == "published"

    async def test_validation_update_triggers_index(self, db_session):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)
        create_result = await create_knowledge_item(
            repo,
            "Validating Item",
            KnowledgeCategory.TECHNOLOGY,
        )
        assert create_result.success is True
        item_id = create_result.item.id

        result = await update_validation_status(
            repo, item_id, ValidationStatus.VALIDATED
        )

        assert result.success is True
        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == item_id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None
        assert entry.validation_status == "validated"


class TestScoreComputation:
    def test_exact_title_match_highest_score(self):
        entry = KnowledgeSearchIndex(
            knowledge_item_id=uuid.uuid4(),
            title="Java Migration",
            content_text="java migration guide",
            tags_text="java",
            labels_text="",
            category="TECHNOLOGY",
            lifecycle_stage="OBSERVED",
            validation_status="DRAFT",
        )

        score = search_index._compute_score("Java Migration", entry)

        assert score >= 10.0

    def test_title_prefix_match_high_score(self):
        entry = KnowledgeSearchIndex(
            knowledge_item_id=uuid.uuid4(),
            title="Java Migration Guide",
            content_text="java migration guide content",
            tags_text="java",
            labels_text="",
            category="TECHNOLOGY",
            lifecycle_stage="OBSERVED",
            validation_status="DRAFT",
        )

        score = search_index._compute_score("Java", entry)

        assert score >= 5.0
        assert score < 10.0

    def test_term_in_content_adds_score(self):
        entry = KnowledgeSearchIndex(
            knowledge_item_id=uuid.uuid4(),
            title="Dependency Tool",
            content_text="tool for analyzing java dependencies",
            tags_text="",
            labels_text="",
            category="TECHNOLOGY",
            lifecycle_stage="OBSERVED",
            validation_status="DRAFT",
        )

        score = search_index._compute_score("java", entry)

        assert score > 0.0
        assert score < 5.0

    def test_tags_boost_score(self):
        entry = KnowledgeSearchIndex(
            knowledge_item_id=uuid.uuid4(),
            title="Some Article",
            content_text="some article content",
            tags_text="java migration",
            labels_text="",
            category="TECHNOLOGY",
            lifecycle_stage="OBSERVED",
            validation_status="DRAFT",
        )

        score = search_index._compute_score("java", entry)

        assert score >= 2.0

    def test_empty_query_returns_zero(self):
        entry = KnowledgeSearchIndex(
            knowledge_item_id=uuid.uuid4(),
            title="Test",
            content_text="test content",
            tags_text="",
            labels_text="",
            category="TECHNOLOGY",
            lifecycle_stage="OBSERVED",
            validation_status="DRAFT",
        )

        score = search_index._compute_score("", entry)

        assert score == 0.0
