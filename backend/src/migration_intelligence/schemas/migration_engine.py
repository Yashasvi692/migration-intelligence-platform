import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from migration_intelligence.schemas.compatibility import CompatibilityReport
from migration_intelligence.schemas.evidence_package import EvidencePackage
from migration_intelligence.schemas.retrieval import RetrievalContext


class Finding(BaseModel):
    finding_id: str = ""
    description: str
    category: str = "general"
    evidence_refs: list[str] = Field(default_factory=list)
    confidence: str = "medium"


class Insight(BaseModel):
    insight_id: str = ""
    description: str
    supporting_finding_ids: list[str] = Field(default_factory=list)
    confidence: str = "medium"


class RiskAssessment(BaseModel):
    risk_id: str = ""
    description: str
    category: str = "technical"
    likelihood: str = "medium"
    impact: str = "medium"
    evidence_refs: list[str] = Field(default_factory=list)
    mitigation: str | None = None
    confidence: str = "medium"


class MigrationAlternative(BaseModel):
    alternative_id: str = ""
    description: str
    expected_benefits: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    complexity: str = "medium"
    evidence_refs: list[str] = Field(default_factory=list)
    confidence: str = "medium"


class Recommendation(BaseModel):
    recommendation_id: str = ""
    action: str
    expected_benefit: str | None = None
    rationale: str | None = None
    dependencies: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    related_risks: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    confidence: str = "medium"


class ConfidenceBreakdown(BaseModel):
    overall: str = "medium"
    evidence_quality: str = "medium"
    evidence_completeness: str = "medium"
    validation_status: str = "medium"
    consistency: str = "medium"
    deterministic_support: str = "medium"


class DecisionExplanation(BaseModel):
    recommendation_id: str
    rationale: str
    supporting_facts: list[str] = Field(default_factory=list)
    evidence_references: list[str] = Field(default_factory=list)
    alternatives_considered: list[str] = Field(default_factory=list)
    confidence_breakdown: ConfidenceBreakdown = Field(
        default_factory=ConfidenceBreakdown
    )


class MigrationIntelligenceResult(BaseModel):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    project_id: uuid.UUID | None = None
    retrieval_context: RetrievalContext | None = None
    evidence_package: EvidencePackage | None = None
    findings: list[Finding] = Field(default_factory=list)
    insights: list[Insight] = Field(default_factory=list)
    compatibility: CompatibilityReport | None = None
    risk_assessments: list[RiskAssessment] = Field(default_factory=list)
    alternatives: list[MigrationAlternative] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    confidence_breakdown: ConfidenceBreakdown = Field(
        default_factory=ConfidenceBreakdown
    )
    explanations: list[DecisionExplanation] = Field(default_factory=list)
    intelligence_metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}
