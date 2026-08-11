import uuid
from unittest.mock import AsyncMock, patch

import pytest
from migration_intelligence.schemas.evidence_package import (
    EvidenceItem,
    EvidencePackage,
)
from migration_intelligence.schemas.migration_engine import MigrationIntelligenceResult
from migration_intelligence.schemas.retrieval import RetrievalRequest
from migration_intelligence.services.explainability import build_explainability_report
from migration_intelligence.services.migration_engine import (
    execute_migration_intelligence,
)


@pytest.mark.asyncio
async def test_full_intelligence_pipeline():
    session = AsyncMock()
    session.get = AsyncMock(return_value=None)
    session.execute = AsyncMock()
    session.execute.return_value.scalars.return_value.all.return_value = []
    session.execute.return_value.scalar.return_value = 0

    with patch(
        "migration_intelligence.services.migration_engine.execute_retrieval"
    ) as mock_ret:
        mock_ret.return_value = EvidencePackage(
            items=[
                EvidenceItem(
                    knowledge_item_id=uuid.uuid4(),
                    title="Python 2 Application",
                    category="technology",
                    relevance_score=9.0,
                    confidence=0.95,
                    description="Legacy Python 2.7 application",
                ),
                EvidenceItem(
                    knowledge_item_id=uuid.uuid4(),
                    title="Django 1.11",
                    category="technology",
                    relevance_score=8.0,
                    confidence=0.9,
                    description="Legacy Django framework",
                ),
            ],
            quality_score=0.85,
            total_items=2,
        )

        request = RetrievalRequest(
            query="Migrate Python 2 Django app to Python 3",
            technologies=["python", "django"],
            migration_objectives=["python3_migration"],
        )

        result = await execute_migration_intelligence(
            session, request, source_tech="python2", target_tech="python3"
        )

        assert isinstance(result, MigrationIntelligenceResult)
        assert result.project_id == request.project_id
        assert len(result.findings) >= 1
        assert result.compatibility is not None
        assert len(result.risk_assessments) >= 1
        assert len(result.alternatives) >= 2
        assert len(result.recommendations) >= 1
        assert result.confidence_breakdown.overall in ("high", "medium", "low")

        report = await build_explainability_report(result)
        assert report["total_recommendations"] >= 1


@pytest.mark.asyncio
async def test_intelligence_without_tech_comparison():
    session = AsyncMock()
    session.get = AsyncMock(return_value=None)
    session.execute = AsyncMock()
    session.execute.return_value.scalars.return_value.all.return_value = []
    session.execute.return_value.scalar.return_value = 0

    with patch(
        "migration_intelligence.services.migration_engine.execute_retrieval"
    ) as mock_ret:
        mock_ret.return_value = EvidencePackage(
            items=[
                EvidenceItem(
                    knowledge_item_id=uuid.uuid4(),
                    title="General Guidance",
                    category="best_practice",
                    relevance_score=5.0,
                    confidence=0.8,
                )
            ],
            quality_score=0.6,
            total_items=1,
        )

        request = RetrievalRequest(query="General migration guidance")
        result = await execute_migration_intelligence(session, request)

        assert len(result.findings) >= 0
        assert result.compatibility is None
        assert len(result.recommendations) >= 1


@pytest.mark.asyncio
async def test_intelligence_empty_evidence():
    session = AsyncMock()
    session.get = AsyncMock(return_value=None)
    session.execute = AsyncMock()
    session.execute.return_value.scalars.return_value.all.return_value = []
    session.execute.return_value.scalar.return_value = 0

    with patch(
        "migration_intelligence.services.migration_engine.execute_retrieval"
    ) as mock_ret:
        mock_ret.return_value = EvidencePackage(
            items=[], quality_score=0.0, total_items=0
        )

        request = RetrievalRequest(query="Unknown technology")
        result = await execute_migration_intelligence(session, request)

        assert result.evidence_package.total_items == 0
        assert result.confidence_breakdown.overall == "low"
        assert len(result.recommendations) >= 1
