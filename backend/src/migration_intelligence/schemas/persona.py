import uuid
from datetime import datetime

from pydantic import BaseModel


class PersonaIntelligenceCreate(BaseModel):
    migration_intelligence_id: uuid.UUID
    persona_profile: str | None = None
    adapted_summary: str | None = None
    prioritized_findings: str | None = None
    adapted_insights: str | None = None
    relevant_risks: str | None = None
    adapted_recommendations: str | None = None
    supporting_rationale: str | None = None
    traceability_references: str | None = None
    persona_metadata: str | None = None


class PersonaIntelligenceUpdate(BaseModel):
    persona_profile: str | None = None
    adapted_summary: str | None = None
    prioritized_findings: str | None = None
    adapted_insights: str | None = None
    relevant_risks: str | None = None
    adapted_recommendations: str | None = None
    supporting_rationale: str | None = None
    traceability_references: str | None = None
    persona_metadata: str | None = None


class PersonaIntelligenceResponse(BaseModel):
    id: uuid.UUID
    migration_intelligence_id: uuid.UUID
    persona_profile: str | None
    adapted_summary: str | None
    prioritized_findings: str | None
    adapted_insights: str | None
    relevant_risks: str | None
    adapted_recommendations: str | None
    supporting_rationale: str | None
    traceability_references: str | None
    persona_metadata: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
