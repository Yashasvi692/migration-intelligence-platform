from unittest.mock import patch

import numpy as np
import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    KnowledgeSearchIndex,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.services import search_index, semantic_index
from sqlalchemy import select


@pytest.fixture
async def indexed_item(db_session):
    data = KnowledgeItemCreate(
        title="Incremental Test Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Test description for incremental indexing",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    await search_index.index_item(db_session, item.id)
    return item


async def _change_stage(db_session, item_id, target):
    item = await db_session.get(KnowledgeItem, item_id)
    item.lifecycle_stage = target
    await db_session.commit()


async def _change_validation(db_session, item_id, target):
    item = await db_session.get(KnowledgeItem, item_id)
    item.validation_status = target
    await db_session.commit()


class TestSearchIncrementalUpdate:
    async def test_none_changed_fields_does_full_index(self, db_session, indexed_item):
        await _change_stage(db_session, indexed_item.id, LifecycleStage.CAPTURED)

        result = await search_index.incremental_update(
            db_session, indexed_item.id, changed_fields=None
        )

        assert result.success is True
        rec = await db_session.get(KnowledgeSearchIndex, indexed_item.id)
        if rec is None:
            stmt = select(KnowledgeSearchIndex).where(
                KnowledgeSearchIndex.knowledge_item_id == indexed_item.id
            )
            rec = (await db_session.execute(stmt)).scalar_one_or_none()
        assert rec is not None

    async def test_content_field_triggers_full_index(self, db_session, indexed_item):
        result = await search_index.incremental_update(
            db_session, indexed_item.id, changed_fields={"title"}
        )

        assert result.success is True

    async def test_lifecycle_only_updates_stage(self, db_session, indexed_item):
        await _change_stage(db_session, indexed_item.id, LifecycleStage.CAPTURED)

        result = await search_index.incremental_update(
            db_session, indexed_item.id, changed_fields={"lifecycle_stage"}
        )

        assert result.success is True
        assert "incrementally" in result.message.lower()

        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == indexed_item.id
        )
        rec = (await db_session.execute(stmt)).scalar_one_or_none()
        assert rec is not None
        assert rec.lifecycle_stage == "captured"
        assert rec.title == "Incremental Test Item"

    async def test_validation_only_updates_status(self, db_session, indexed_item):
        await _change_validation(
            db_session, indexed_item.id, ValidationStatus.VALIDATED
        )

        result = await search_index.incremental_update(
            db_session, indexed_item.id, changed_fields={"validation_status"}
        )

        assert result.success is True
        assert "incrementally" in result.message.lower()

        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == indexed_item.id
        )
        rec = (await db_session.execute(stmt)).scalar_one_or_none()
        assert rec is not None
        assert rec.validation_status == "validated"

    async def test_no_existing_record_falls_back_to_full(
        self, db_session, indexed_item
    ):
        stmt = select(KnowledgeSearchIndex).where(
            KnowledgeSearchIndex.knowledge_item_id == indexed_item.id
        )
        rec = (await db_session.execute(stmt)).scalar_one_or_none()
        if rec is not None:
            await db_session.delete(rec)
            await db_session.commit()

        result = await search_index.incremental_update(
            db_session, indexed_item.id, changed_fields={"lifecycle_stage"}
        )

        assert result.success is True

    async def test_nonexistent_item_returns_error(self, db_session):
        import uuid

        result = await search_index.incremental_update(
            db_session, uuid.uuid4(), changed_fields={"lifecycle_stage"}
        )

        assert result.success is False


def _deterministic_embedding(text: str) -> np.ndarray:
    base = np.zeros(384, dtype=np.float32)
    for i, c in enumerate(text):
        base[i % 384] += ord(c) * 0.01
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


class TestSemanticIncrementalUpdate:
    async def test_none_changed_fields_does_full_index(
        self, db_session, indexed_item, mock_embedding
    ):
        mock_embedding.reset_mock()

        result = await semantic_index.incremental_update(
            db_session, indexed_item.id, changed_fields=None
        )

        assert result.success is True
        mock_embedding.assert_called_once()

    async def test_content_field_triggers_full_index(
        self, db_session, indexed_item, mock_embedding
    ):
        mock_embedding.reset_mock()

        result = await semantic_index.incremental_update(
            db_session, indexed_item.id, changed_fields={"title"}
        )

        assert result.success is True
        mock_embedding.assert_called_once()

    async def test_lifecycle_change_skips_embedding(
        self, db_session, indexed_item, mock_embedding
    ):
        mock_embedding.reset_mock()

        result = await semantic_index.incremental_update(
            db_session, indexed_item.id, changed_fields={"lifecycle_stage"}
        )

        assert result.success is True
        assert "no embedding update needed" in result.message.lower()
        mock_embedding.assert_not_called()

    async def test_validation_change_skips_embedding(
        self, db_session, indexed_item, mock_embedding
    ):
        mock_embedding.reset_mock()

        result = await semantic_index.incremental_update(
            db_session, indexed_item.id, changed_fields={"validation_status"}
        )

        assert result.success is True
        assert "no embedding update needed" in result.message.lower()
        mock_embedding.assert_not_called()
