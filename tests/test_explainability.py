import uuid

import pytest
from migration_intelligence.schemas.evidence_package import (
    EvidenceItem,
    EvidencePackage,
)
from migration_intelligence.schemas.migration_engine import (
    ConfidenceBreakdown,
    MigrationAlternative,
    MigrationIntelligenceResult,
    Recommendation,
)
from migration_intelligence.services.explainability import (
    build_explainability_report,
    explain_confidence,
    explain_recommendation,
    trace_evidence,
)


class TestTraceEvidence:
    @pytest.mark.asyncio
    async def test_traces_evidence_by_ref(self):
        item_id = uuid.uuid4()
        rec = Recommendation(
            recommendation_id="R01",
            action="Test",
            rationale="Because",
            evidence_refs=[str(item_id)],
            confidence="high",
        )
        package = EvidencePackage(
            items=[
                EvidenceItem(
                    knowledge_item_id=item_id,
                    title="Test Item",
                    category="technology",
                    relevance_score=5.0,
                    confidence=0.9,
                )
            ]
        )
        traces = await trace_evidence(rec, package)
        assert len(traces) == 1
        assert traces[0].knowledge_item_id == item_id

    @pytest.mark.asyncio
    async def test_falls_back_to_first_items(self):
        rec = Recommendation(
            recommendation_id="R01",
            action="Test",
            rationale="Because",
            confidence="medium",
        )
        package = EvidencePackage(
            items=[
                EvidenceItem(
                    knowledge_item_id=uuid.uuid4(),
                    title="Fallback Item",
                    category="technology",
                    relevance_score=3.0,
                    confidence=0.7,
                )
            ]
        )
        traces = await trace_evidence(rec, package)
        assert len(traces) >= 1


class TestExplainRecommendation:
    @pytest.mark.asyncio
    async def test_builds_explanation(self):
        item_id = uuid.uuid4()
        rec = Recommendation(
            recommendation_id="R01",
            action="Migrate to Python 3",
            rationale="Python 2 is EOL since 2020",
            evidence_refs=[str(item_id)],
            confidence="high",
        )
        package = EvidencePackage(
            items=[
                EvidenceItem(
                    knowledge_item_id=item_id,
                    title="Python 2 EOL Notice",
                    category="risk",
                    relevance_score=9.0,
                    confidence=0.95,
                )
            ]
        )
        explanation = await explain_recommendation(
            rec, package, alternatives=["Full migration"]
        )
        assert explanation.recommendation_id == "R01"
        assert len(explanation.supporting_facts) > 0


class TestExplainConfidence:
    @pytest.mark.asyncio
    async def test_low_confidence_no_evidence(self):
        rec = Recommendation(
            recommendation_id="R01", action="Test", confidence="low", rationale=""
        )
        package = EvidencePackage()
        breakdown = await explain_confidence(rec, package)
        assert breakdown.overall == "low"

    @pytest.mark.asyncio
    async def test_higher_confidence_with_evidence(self):
        rec = Recommendation(
            recommendation_id="R01", action="Test", confidence="high", rationale=""
        )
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
        )
        breakdown = await explain_confidence(rec, package)
        assert breakdown.overall in ("high", "medium")


class TestBuildExplainabilityReport:
    @pytest.mark.asyncio
    async def test_builds_full_report(self):
        result = MigrationIntelligenceResult(
            recommendations=[
                Recommendation(
                    recommendation_id="R01",
                    action="Test",
                    rationale="Rationale",
                    evidence_refs=[],
                    confidence="medium",
                )
            ],
            alternatives=[
                MigrationAlternative(
                    alternative_id="A01",
                    description="Full migration",
                    expected_benefits=["Clean cutover"],
                    complexity="high",
                )
            ],
            evidence_package=EvidencePackage(
                items=[
                    EvidenceItem(
                        knowledge_item_id=uuid.uuid4(),
                        title="Test Item",
                        category="technology",
                        relevance_score=5.0,
                        confidence=0.9,
                    )
                ],
                total_items=1,
            ),
            confidence_breakdown=ConfidenceBreakdown(overall="high"),
        )
        report = await build_explainability_report(result)
        assert report["total_recommendations"] == 1
        assert report["total_evidence_items"] == 1
        assert len(report["explanations"]) == 1
