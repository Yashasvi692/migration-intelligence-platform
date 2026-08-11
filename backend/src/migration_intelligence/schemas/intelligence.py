import uuid
from datetime import datetime

from pydantic import BaseModel

from migration_intelligence.models.intelligence import (
    MigrationConfidenceLevel,
)


class MigrationIntelligenceCreate(BaseModel):
    project_id: uuid.UUID
    decision_context: str | None = None
    findings: str | None = None
    insights: str | None = None
    compatibility_analysis: str | None = None
    risk_assessment: str | None = None
    alternative_analysis: str | None = None
    recommendations: str | None = None
    confidence_level: MigrationConfidenceLevel | None = None
    supporting_evidence: str | None = None
    intelligence_metadata: str | None = None


class MigrationIntelligenceUpdate(BaseModel):
    decision_context: str | None = None
    findings: str | None = None
    insights: str | None = None
    compatibility_analysis: str | None = None
    risk_assessment: str | None = None
    alternative_analysis: str | None = None
    recommendations: str | None = None
    confidence_level: MigrationConfidenceLevel | None = None
    supporting_evidence: str | None = None
    intelligence_metadata: str | None = None


class MigrationIntelligenceResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    decision_context: str | None
    findings: str | None
    insights: str | None
    compatibility_analysis: str | None
    risk_assessment: str | None
    alternative_analysis: str | None
    recommendations: str | None
    confidence_level: MigrationConfidenceLevel | None
    supporting_evidence: str | None
    intelligence_metadata: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
