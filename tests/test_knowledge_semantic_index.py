import uuid
from unittest.mock import patch

import numpy as np
import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeEmbedding,
    KnowledgeItem,
    KnowledgeMetadata,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.services import semantic_index
from migration_intelligence.services.knowledge import (
    create_knowledge_item,
    publish_knowledge_item,
    transition_lifecycle_stage,
    update_validation_status,
)
from sqlalchemy import select


def _deterministic_embedding(text: str) -> np.ndarray:
    base = np.zeros(384, dtype=np.float32)
    for i, c in enumerate(text):
        base[i % 384] += ord(c) * 0.01
    base[0] = 1.0
    norm = np.linalg.norm(base)
    if norm > 0:
        base = base / norm
    return base


@pytest.fixture(autouse=True)
def mock_embedding():
    with patch.object(
        semantic_index, "generate_embedding", side_effect=_deterministic_embedding
    ) as mock:
        yield mock


@pytest.fixture
async def sample_item(db_session):
    data = KnowledgeItemCreate(
        title="Java Dependency Analysis",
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
    async def test_index_new_item(self, db_session, sample_item):
        result = await semantic_index.index_item(db_session, sample_item.id)

        assert result.success is True
        assert result.knowledge_item_id == sample_item.id

        stmt = select(KnowledgeEmbedding).where(
            KnowledgeEmbedding.knowledge_item_id == sample_item.id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None
        assert entry.model_name == "all-MiniLM-L6-v2"
        assert entry.dimension == 384
        assert len(entry.embedding) > 0

    async def test_index_nonexistent_item(self, db_session):
        result = await semantic_index.index_item(db_session, uuid.uuid4())

        assert result.success is False
        assert "not found" in result.message

    async def test_reindex_existing_item(self, db_session, sample_item):
        await semantic_index.index_item(db_session, sample_item.id)
        result = await semantic_index.index_item(db_session, sample_item.id)

        assert result.success is True

        stmt = select(KnowledgeEmbedding).where(
            KnowledgeEmbedding.knowledge_item_id == sample_item.id
        )
        entries = list((await db_session.execute(stmt)).scalars().all())
        assert len(entries) == 1

    async def test_index_item_with_metadata(
        self, db_session, sample_item, sample_metadata
    ):
        result = await semantic_index.index_item(db_session, sample_item.id)

        assert result.success is True
        stmt = select(KnowledgeEmbedding).where(
            KnowledgeEmbedding.knowledge_item_id == sample_item.id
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

        count = await semantic_index.reindex_all(db_session)

        assert count >= 2

    async def test_reindex_all_returns_count(self, db_session):
        count = await semantic_index.reindex_all(db_session)
        assert count >= 0


class TestSearch:
    @pytest.fixture(autouse=True)
    async def _clean_embeddings(self, db_session):
        stmt = select(KnowledgeEmbedding)
        result = await db_session.execute(stmt)
        for entry in result.scalars().all():
            await db_session.delete(entry)
        await db_session.commit()

    async def test_search_finds_similar_items(self, db_session):
        data = KnowledgeItemCreate(
            title="Python Migration Guide",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            description="How to migrate Python applications",
            lifecycle_stage=LifecycleStage.PUBLISHED,
            validation_status=ValidationStatus.VALIDATED,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await semantic_index.index_item(db_session, item.id)

        results = await semantic_index.search(db_session, "Python migration")

        assert results.total >= 1
        assert any(r.title == "Python Migration Guide" for r in results.results)

    async def test_search_results_ordered_by_similarity(self, db_session):
        data_java = KnowledgeItemCreate(
            title="Java Migration Guide",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            description="Comprehensive guide for Java migration",
            lifecycle_stage=LifecycleStage.PUBLISHED,
            validation_status=ValidationStatus.VALIDATED,
        )
        data_python = KnowledgeItemCreate(
            title="Python Basics",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            description="Introduction to Python programming",
            lifecycle_stage=LifecycleStage.OBSERVED,
            validation_status=ValidationStatus.DRAFT,
        )
        item_java = KnowledgeItem(**data_java.model_dump())
        item_python = KnowledgeItem(**data_python.model_dump())
        db_session.add_all([item_java, item_python])
        await db_session.commit()

        await semantic_index.index_item(db_session, item_java.id)
        await semantic_index.index_item(db_session, item_python.id)

        results = await semantic_index.search(db_session, "Java migration")

        assert results.total >= 1
        scores = [r.score for r in results.results]
        assert scores == sorted(scores, reverse=True)

    async def test_search_limit(self, db_session):
        for i in range(5):
            data = KnowledgeItemCreate(
                title=f"Item {i}",
                knowledge_category=KnowledgeCategory.TECHNOLOGY,
            )
            item = KnowledgeItem(**data.model_dump())
            db_session.add(item)
            await db_session.commit()
            await semantic_index.index_item(db_session, item.id)

        results = await semantic_index.search(db_session, "item", limit=2)

        assert results.limit == 2
        assert len(results.results) == 2

    async def test_search_no_results(self, db_session):
        results = await semantic_index.search(db_session, "zzzznonexistent")

        assert results.total <= results.limit
        assert len(results.results) <= results.limit

    async def test_search_with_category_filter(self, db_session):
        data_tech = KnowledgeItemCreate(
            title="Tech Item",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
        )
        data_mig = KnowledgeItemCreate(
            title="Migration Item",
            knowledge_category=KnowledgeCategory.MIGRATION,
        )
        item_tech = KnowledgeItem(**data_tech.model_dump())
        item_mig = KnowledgeItem(**data_mig.model_dump())
        db_session.add_all([item_tech, item_mig])
        await db_session.commit()
        await semantic_index.index_item(db_session, item_tech.id)
        await semantic_index.index_item(db_session, item_mig.id)

        results = await semantic_index.search(db_session, "item", category="migration")

        assert results.total >= 1
        assert all(r.category == "migration" for r in results.results)

    async def test_search_with_lifecycle_filter(self, db_session):
        data = KnowledgeItemCreate(
            title="Test Item",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            lifecycle_stage=LifecycleStage.OBSERVED,
            validation_status=ValidationStatus.DRAFT,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await semantic_index.index_item(db_session, item.id)

        results = await semantic_index.search(
            db_session, "test", lifecycle_stage="observed"
        )

        assert results.total >= 1

    async def test_search_with_validation_filter(self, db_session):
        data = KnowledgeItemCreate(
            title="Test Item",
            knowledge_category=KnowledgeCategory.TECHNOLOGY,
            lifecycle_stage=LifecycleStage.OBSERVED,
            validation_status=ValidationStatus.DRAFT,
        )
        item = KnowledgeItem(**data.model_dump())
        db_session.add(item)
        await db_session.commit()
        await semantic_index.index_item(db_session, item.id)

        results = await semantic_index.search(
            db_session, "test", validation_status="draft"
        )

        assert results.total >= 1


class TestAutoIndexOnKnowledgeService:
    async def test_create_triggers_embedding(self, db_session):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)

        result = await create_knowledge_item(
            repo,
            "Auto-Embedded Item",
            KnowledgeCategory.TECHNOLOGY,
        )

        assert result.success is True
        assert result.item is not None

        stmt = select(KnowledgeEmbedding).where(
            KnowledgeEmbedding.knowledge_item_id == result.item.id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None
        assert entry.model_name == "all-MiniLM-L6-v2"

    async def test_publish_triggers_embedding(self, db_session):
        from migration_intelligence.models.evidence import EvidenceRecord
        from migration_intelligence.models.knowledge import (
            KnowledgeMetadata,
            KnowledgeRelationship,
            RelationshipType,
        )
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )
        from migration_intelligence.schemas.knowledge import (
            KnowledgeItemUpdate,
        )

        repo = KnowledgeRepository(db_session)
        create_result = await create_knowledge_item(
            repo,
            "Publishable Semantic Item",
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
        stmt = select(KnowledgeEmbedding).where(
            KnowledgeEmbedding.knowledge_item_id == item_id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None

    async def test_validation_update_triggers_embedding(self, db_session):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)
        create_result = await create_knowledge_item(
            repo,
            "Validating Semantic Item",
            KnowledgeCategory.TECHNOLOGY,
        )
        assert create_result.success is True
        item_id = create_result.item.id

        result = await update_validation_status(
            repo, item_id, ValidationStatus.VALIDATED
        )

        assert result.success is True
        stmt = select(KnowledgeEmbedding).where(
            KnowledgeEmbedding.knowledge_item_id == item_id
        )
        entry = (await db_session.execute(stmt)).scalar_one_or_none()
        assert entry is not None


class TestEmbeddingGeneration:
    def test_serialize_deserialize_roundtrip(self):
        original = np.array([0.1, 0.2, 0.3, 0.4], dtype=np.float32)
        blob = semantic_index._serialize(original)
        restored = semantic_index._deserialize(blob)
        np.testing.assert_array_almost_equal(original, restored)

    def test_cosine_similarity_identical(self):
        v = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        score = semantic_index._cosine_similarity(v, v)
        assert score == pytest.approx(1.0)

    def test_cosine_similarity_orthogonal(self):
        a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        b = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        score = semantic_index._cosine_similarity(a, b)
        assert score == pytest.approx(0.0)

    def test_cosine_similarity_partial(self):
        a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        b = np.array([0.5, 0.5, 0.0], dtype=np.float32)
        expected = np.dot(a, b)
        score = semantic_index._cosine_similarity(a, b)
        assert score == pytest.approx(float(expected))

    def test_build_embedding_text_with_metadata(self, sample_item, sample_metadata):
        text = semantic_index._build_embedding_text(sample_item, sample_metadata)
        assert "Java Dependency Analysis" in text
        assert "java" in text
        assert "spring" in text

    def test_build_embedding_text_without_metadata(self, sample_item):
        text = semantic_index._build_embedding_text(sample_item, None)
        assert "Java Dependency Analysis" in text
