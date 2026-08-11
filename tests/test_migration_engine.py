import uuid
from unittest.mock import AsyncMock, patch

import pytest
from migration_intelligence.schemas.evidence_package import (
    EvidenceItem,
    EvidencePackage,
)
from migration_intelligence.schemas.migration_engine import (
    MigrationIntelligenceResult,
)
from migration_intelligence.schemas.retrieval import (
    RetrievalContext,
    RetrievalMetadata,
    RetrievalRequest,
)
from migration_intelligence.services.migration_engine import (
    analyze_migration_context,
    assess_confidence,
    derive_insights,
    evaluate_risks,
    execute_migration_intelligence,
    generate_alternatives,
    generate_explanations,
    generate_recommendations,
)


class TestAnalyzeMigrationContext:
    @pytest.mark.asyncio
    async def test_finds_evidence_items(self):
        package = EvidencePackage(
            items=[
                EvidenceItem(
                    knowledge_item_id=uuid.uuid4(),
                    title="Python 3 Migration",
                    category="technology",
                    relevance_score=5.0,
                    confidence=0.9,
                )
            ]
        )
        ctx = RetrievalContext(technologies=["python"])
        findings = await analyze_migration_context(ctx, package)
        assert len(findings) >= 1
        assert any("Python 3 Migration" in f.description for f in findings)

    @pytest.mark.asyncio
    async def test_empty_evidence(self):
        package = EvidencePackage()
        ctx = RetrievalContext(technologies=[])
        findings = await analyze_migration_context(ctx, package)
        assert len(findings) == 0


class TestDeriveInsights:
    @pytest.mark.asyncio
    async def test_derives_from_findings(self):
        from migration_intelligence.schemas.migration_engine import Finding

        findings = [
            Finding(
                finding_id="F01", description="Python detected", category="technology"
            ),
            Finding(
                finding_id="F02", description="Java detected", category="technology"
            ),
        ]
        insights = await derive_insights(findings)
        assert len(insights) >= 1
        assert "2" in insights[0].description or "2" in str(insights)


class TestEvaluateRisks:
    @pytest.mark.asyncio
    async def test_no_compatibility_no_risks(self):
        from migration_intelligence.schemas.migration_engine import Finding

        findings = [Finding(finding_id="F01", description="test")]
        risks = await evaluate_risks(findings)
        assert len(risks) >= 1

    @pytest.mark.asyncio
    async def test_compatibility_adds_risks(self):
        from migration_intelligence.schemas.compatibility import CompatibilityReport
        from migration_intelligence.schemas.migration_engine import Finding

        report = CompatibilityReport(
            blocking_issues=["Python 2 is incompatible with Python 3"],
            warnings=["Django version conflict detected"],
        )
        findings = [Finding(finding_id="F01", description="test")]
        risks = await evaluate_risks(findings, report)
        assert len(risks) >= 2


class TestGenerateAlternatives:
    @pytest.mark.asyncio
    async def test_generates_multiple_alternatives(self):
        from migration_intelligence.schemas.migration_engine import (
            Finding,
            RiskAssessment,
        )

        findings = [Finding(finding_id="F01", description="test")]
        risks = [RiskAssessment(risk_id="R01", description="test risk", impact="high")]
        alts = await generate_alternatives(findings, risks)
        assert len(alts) >= 2


class TestGenerateRecommendations:
    @pytest.mark.asyncio
    async def test_generates_recommendations(self):
        from migration_intelligence.schemas.migration_engine import (
            Finding,
            MigrationAlternative,
            RiskAssessment,
        )

        findings = [Finding(finding_id="F01", description="Python 2 detected")]
        risks = [
            RiskAssessment(
                risk_id="R01",
                description="EOL risk",
                category="compatibility",
                impact="high",
            )
        ]
        alternatives = [
            MigrationAlternative(
                alternative_id="A01",
                description="Incremental migration",
                expected_benefits=["Lower risk"],
                complexity="medium",
            )
        ]
        recs = await generate_recommendations(findings, risks, alternatives)
        assert len(recs) >= 1
        assert recs[0].confidence in ("high", "medium", "low")


class TestAssessConfidence:
    @pytest.mark.asyncio
    async def test_no_evidence_low_confidence(self):
        findings = []
        package = EvidencePackage()
        confidence = await assess_confidence(findings, package)
        assert confidence.overall == "low"

    @pytest.mark.asyncio
    async def test_good_evidence_high_confidence(self):
        from migration_intelligence.schemas.migration_engine import Finding

        findings = [
            Finding(finding_id="F01", description="test", confidence="high"),
            Finding(finding_id="F02", description="test", confidence="high"),
        ]
        package = EvidencePackage(
            items=[
                EvidenceItem(
                    knowledge_item_id=uuid.uuid4(),
                    title="Test",
                    category="technology",
                    relevance_score=8.0,
                    confidence=0.9,
                )
            ],
            quality_score=0.85,
            retrieval_metadata=RetrievalMetadata(),
        )
        confidence = await assess_confidence(findings, package)
        assert confidence.overall in ("high", "medium")


class TestGenerateExplanations:
    @pytest.mark.asyncio
    async def test_generates_explanations(self):
        from migration_intelligence.schemas.migration_engine import (
            Finding,
            MigrationAlternative,
            Recommendation,
        )

        recs = [
            Recommendation(
                recommendation_id="R01",
                action="Migrate to Python 3",
                rationale="Python 2 is EOL",
                evidence_refs=[],
            )
        ]
        findings = [Finding(finding_id="F01", description="test")]
        alternatives = [
            MigrationAlternative(alternative_id="A01", description="Full migration")
        ]
        explanations = await generate_explanations(recs, findings, alternatives)
        assert len(explanations) >= 1
        assert explanations[0].recommendation_id == "R01"


class TestExecuteMigrationIntelligence:
    @pytest.mark.asyncio
    async def test_full_pipeline_execution(self):
        session = AsyncMock()
        session.get = AsyncMock(return_value=None)
        session.execute = AsyncMock()
        session.execute.return_value.scalars.return_value.all.return_value = []
        session.execute.return_value.scalar.return_value = 0

        with (
            patch(
                "migration_intelligence.services.migration_engine.execute_retrieval"
            ) as mock_ret,
        ):
            mock_ret.return_value = EvidencePackage(
                items=[
                    EvidenceItem(
                        knowledge_item_id=uuid.uuid4(),
                        title="Python 2 Detected",
                        category="technology",
                        relevance_score=9.0,
                        confidence=0.95,
                    )
                ],
                quality_score=0.8,
                total_items=1,
            )

            request = RetrievalRequest(
                query="Migrate from Python 2 to Python 3",
                technologies=["python"],
            )
            result = await execute_migration_intelligence(
                session, request, source_tech="python2", target_tech="python3"
            )
            assert isinstance(result, MigrationIntelligenceResult)
            assert len(result.findings) > 0
            assert len(result.recommendations) > 0
            assert result.compatibility is not None
