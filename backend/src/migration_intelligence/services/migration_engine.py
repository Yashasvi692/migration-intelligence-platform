from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.schemas.compatibility import CompatibilityReport
from migration_intelligence.schemas.evidence_package import EvidencePackage
from migration_intelligence.schemas.migration_engine import (
    ConfidenceBreakdown,
    DecisionExplanation,
    Finding,
    Insight,
    MigrationAlternative,
    MigrationIntelligenceResult,
    Recommendation,
    RiskAssessment,
)
from migration_intelligence.schemas.retrieval import RetrievalContext, RetrievalRequest
from migration_intelligence.services.compatibility import generate_compatibility_report
from migration_intelligence.services.retrieval import (
    build_retrieval_context,
    execute_retrieval,
)


async def analyze_migration_context(
    context: RetrievalContext,
    evidence: EvidencePackage,
) -> list[Finding]:
    findings: list[Finding] = []
    seen: set[str] = set()

    for item in evidence.items:
        if item.title and item.title not in seen:
            seen.add(item.title)
            findings.append(
                Finding(
                    finding_id=f"F{len(findings) + 1:02d}",
                    description=f"Found technology/pattern: {item.title}",
                    category=item.category,
                    confidence="high" if item.confidence >= 0.7 else "medium",
                    evidence_refs=[str(item.knowledge_item_id)],
                )
            )

    if context and context.technologies:
        for tech in context.technologies:
            if tech not in seen:
                findings.append(
                    Finding(
                        finding_id=f"F{len(findings) + 1:02d}",
                        description=f"Context mentions technology: {tech}",
                        category="context",
                        confidence="medium",
                    )
                )

    return findings


async def derive_insights(findings: list[Finding]) -> list[Insight]:
    insights: list[Insight] = []
    tech_findings = [f for f in findings if f.category in ("technology", "context")]

    if tech_findings:
        insights.append(
            Insight(
                insight_id="I01",
                description=f"Migration involves {len(tech_findings)} technology components.",
                supporting_finding_ids=[f.finding_id for f in tech_findings],
                confidence="medium",
            )
        )

    return insights


async def evaluate_risks(
    findings: list[Finding],
    compatibility: CompatibilityReport | None = None,
) -> list[RiskAssessment]:
    risks: list[RiskAssessment] = []

    if compatibility:
        for issue in compatibility.blocking_issues:
            risks.append(
                RiskAssessment(
                    risk_id=f"R{len(risks) + 1:02d}",
                    description=issue,
                    category="compatibility",
                    likelihood="high",
                    impact="high",
                    confidence="high",
                )
            )
        for warn in compatibility.warnings:
            risks.append(
                RiskAssessment(
                    risk_id=f"R{len(risks) + 1:02d}",
                    description=warn,
                    category="compatibility",
                    likelihood="medium",
                    impact="medium",
                    confidence="medium",
                )
            )

    if not risks:
        risks.append(
            RiskAssessment(
                risk_id="R01",
                description="No significant risks identified from available evidence.",
                category="general",
                likelihood="low",
                impact="low",
                confidence="low",
            )
        )

    return risks


async def generate_alternatives(
    findings: list[Finding],
    risks: list[RiskAssessment],
) -> list[MigrationAlternative]:
    alternatives: list[MigrationAlternative] = []

    major_risks = [r for r in risks if r.impact in ("high", "medium")]
    if major_risks:
        alternatives.append(
            MigrationAlternative(
                alternative_id="A01",
                description="Incremental migration — address high-impact risks first.",
                expected_benefits=["Reduced risk exposure", "Iterative validation"],
                limitations=["Longer overall timeline"],
                risks=[r.description for r in major_risks],
                complexity="medium",
                confidence="medium",
            )
        )

    alternatives.append(
        MigrationAlternative(
            alternative_id="A02",
            description="Full migration — complete transition to target platform.",
            expected_benefits=["Single coordinated effort", "Clean cutover"],
            limitations=["Higher initial risk", "Significant upfront investment"],
            complexity="high",
            confidence="medium",
        )
    )

    alternatives.append(
        MigrationAlternative(
            alternative_id="A03",
            description="Hybrid approach — migrate core components first, then periphery.",
            expected_benefits=["Balanced risk profile", "Early value delivery"],
            limitations=["Temporary integration complexity"],
            complexity="medium",
            confidence="low",
        )
    )

    return alternatives


async def generate_recommendations(
    findings: list[Finding],
    risks: list[RiskAssessment],
    alternatives: list[MigrationAlternative],
) -> list[Recommendation]:
    recs: list[Recommendation] = []

    if alternatives:
        preferred = alternatives[0]
        recs.append(
            Recommendation(
                recommendation_id="R01",
                action=preferred.description,
                expected_benefit="; ".join(preferred.expected_benefits),
                rationale="Recommended based on lowest risk profile.",
                related_risks=preferred.risks,
                confidence=preferred.confidence,
            )
        )

    if findings:
        recs.append(
            Recommendation(
                recommendation_id="R02",
                action="Document all discovered technologies and dependencies.",
                expected_benefit="Improved migration planning accuracy.",
                rationale=f"Found {len(findings)} technology observations requiring review.",
                confidence="high",
            )
        )

    if not recs:
        recs.append(
            Recommendation(
                recommendation_id="R01",
                action="Conduct detailed migration assessment.",
                expected_benefit="Clear understanding of migration scope.",
                rationale="Insufficient evidence for specific recommendations.",
                confidence="low",
            )
        )

    return recs


async def assess_confidence(
    findings: list[Finding],
    evidence: EvidencePackage,
) -> ConfidenceBreakdown:
    if not evidence.items:
        return ConfidenceBreakdown(
            overall="low",
            evidence_quality="low",
            evidence_completeness="low",
            validation_status="low",
            consistency="low",
            deterministic_support="low",
        )

    high_conf = sum(1 for f in findings if f.confidence == "high")
    total = len(findings) or 1
    ev_quality = (
        "high"
        if evidence.quality_score >= 0.7
        else ("medium" if evidence.quality_score >= 0.4 else "low")
    )

    return ConfidenceBreakdown(
        overall="high"
        if ev_quality == "high" and high_conf / total > 0.5
        else "medium",
        evidence_quality=ev_quality,
        evidence_completeness="medium" if evidence.total_items > 0 else "low",
        validation_status="medium",
        consistency="high" if evidence.quality_score >= 0.6 else "medium",
        deterministic_support="medium",
    )


async def generate_explanations(
    recommendations: list[Recommendation],
    findings: list[Finding],
    alternatives: list[MigrationAlternative],
) -> list[DecisionExplanation]:
    explanations: list[DecisionExplanation] = []

    for rec in recommendations:
        supporting = [
            f.description for f in findings if f.finding_id in (rec.evidence_refs or [])
        ]
        alt_descs = [a.description for a in alternatives]
        explanations.append(
            DecisionExplanation(
                recommendation_id=rec.recommendation_id,
                rationale=rec.rationale
                or "Recommended based on analysis of available evidence.",
                supporting_facts=supporting or [f.description for f in findings[:3]],
                evidence_references=rec.evidence_refs,
                alternatives_considered=alt_descs,
            )
        )

    return explanations


async def execute_migration_intelligence(
    session: AsyncSession,
    request: RetrievalRequest,
    *,
    source_tech: str | None = None,
    target_tech: str | None = None,
) -> MigrationIntelligenceResult:
    context = build_retrieval_context(request)

    evidence = await execute_retrieval(session, request)

    findings = await analyze_migration_context(context, evidence)

    insights = await derive_insights(findings)

    compatibility = None
    if source_tech and target_tech:
        compatibility = await generate_compatibility_report(
            source_tech,
            target_tech,
        )

    risks = await evaluate_risks(findings, compatibility)

    alternatives = await generate_alternatives(findings, risks)

    recommendations = await generate_recommendations(findings, risks, alternatives)

    confidence = await assess_confidence(findings, evidence)

    explanations = await generate_explanations(recommendations, findings, alternatives)

    return MigrationIntelligenceResult(
        project_id=request.project_id,
        retrieval_context=context,
        evidence_package=evidence,
        findings=findings,
        insights=insights,
        compatibility=compatibility,
        risk_assessments=risks,
        alternatives=alternatives,
        recommendations=recommendations,
        confidence_breakdown=confidence,
        explanations=explanations,
        intelligence_metadata={
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "evidence_items": evidence.total_items,
            "findings_count": len(findings),
            "recommendations_count": len(recommendations),
        },
    )
