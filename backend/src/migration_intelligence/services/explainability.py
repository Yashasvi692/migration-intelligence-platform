from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from migration_intelligence.schemas.evidence_package import EvidencePackage
from migration_intelligence.schemas.migration_engine import (
    ConfidenceBreakdown,
    DecisionExplanation,
    MigrationIntelligenceResult,
    Recommendation,
)


@dataclass
class EvidenceTrace:
    knowledge_item_id: uuid.UUID
    title: str
    source: str
    relevance_score: float
    confidence: float
    relationship_summary: str | None = None
    provenance: dict = field(default_factory=dict)


@dataclass
class ExplanationDetail:
    recommendation_id: str
    recommendation_action: str
    rationale: str
    supporting_evidence: list[EvidenceTrace] = field(default_factory=list)
    alternatives: list[str] = field(default_factory=list)
    confidence_breakdown: dict = field(default_factory=dict)


async def trace_evidence(
    recommendation: Recommendation,
    package: EvidencePackage,
) -> list[EvidenceTrace]:
    traces: list[EvidenceTrace] = []
    for evidence_ref in recommendation.evidence_refs or []:
        for item in package.items:
            if str(item.knowledge_item_id) == evidence_ref:
                traces.append(
                    EvidenceTrace(
                        knowledge_item_id=item.knowledge_item_id,
                        title=item.title,
                        source=item.source,
                        relevance_score=item.relevance_score,
                        confidence=item.confidence,
                        provenance=item.provenance,
                    )
                )
                break

    if not traces:
        for item in package.items[:3]:
            traces.append(
                EvidenceTrace(
                    knowledge_item_id=item.knowledge_item_id,
                    title=item.title,
                    source=item.source,
                    relevance_score=item.relevance_score,
                    confidence=item.confidence,
                )
            )

    return traces


async def explain_recommendation(
    recommendation: Recommendation,
    package: EvidencePackage,
    alternatives: list[str] | None = None,
) -> DecisionExplanation:
    traces = await trace_evidence(recommendation, package)
    return DecisionExplanation(
        recommendation_id=recommendation.recommendation_id,
        rationale=recommendation.rationale or "See supporting evidence.",
        supporting_facts=[t.title for t in traces],
        evidence_references=[str(t.knowledge_item_id) for t in traces],
        alternatives_considered=alternatives or [],
    )


async def explain_confidence(
    recommendation: Recommendation,
    package: EvidencePackage,
) -> ConfidenceBreakdown:
    if not package.items:
        return ConfidenceBreakdown(overall="low")

    ev_quality = (
        "high"
        if package.quality_score >= 0.7
        else ("medium" if package.quality_score >= 0.4 else "low")
    )
    conf_map = {"high": "high", "medium": "medium", "low": "low"}
    return ConfidenceBreakdown(
        overall=conf_map.get(recommendation.confidence, "low"),
        evidence_quality=ev_quality,
        evidence_completeness="medium" if package.total_items > 0 else "low",
        validation_status="medium",
        consistency=ev_quality,
        deterministic_support="medium" if package.total_items > 0 else "low",
    )


async def build_explainability_report(
    result: MigrationIntelligenceResult,
) -> dict:
    explanations = []
    for rec in result.recommendations:
        package = result.evidence_package
        traces = await trace_evidence(rec, package) if package else []
        explanations.append(
            ExplanationDetail(
                recommendation_id=rec.recommendation_id,
                recommendation_action=rec.action,
                rationale=rec.rationale or "",
                supporting_evidence=traces,
                alternatives=[a.description for a in result.alternatives],
                confidence_breakdown=result.confidence_breakdown.model_dump(),
            )
        )

    return {
        "intelligence_id": str(result.id),
        "total_recommendations": len(result.recommendations),
        "total_evidence_items": result.evidence_package.total_items
        if result.evidence_package
        else 0,
        "overall_confidence": result.confidence_breakdown.overall,
        "explanations": [
            e.__dict__ if hasattr(e, "__dict__") else e for e in explanations
        ],
    }
