from pydantic import BaseModel, Field


class PersonaProfile(BaseModel):
    persona_id: str
    name: str
    role: str
    functional_area: str = ""
    stakeholder_category: str = "general"


class PersonaDefinition(BaseModel):
    profile: PersonaProfile
    responsibilities: list[str] = Field(default_factory=list)
    decision_authority: list[str] = Field(default_factory=list)
    technical_expertise: str = "medium"
    information_priorities: list[str] = Field(default_factory=list)
    communication_preferences: dict = Field(default_factory=dict)
    adaptation_preferences: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class PersonaAdaptationResult(BaseModel):
    persona_id: str
    adapted_summary: str = ""
    prioritized_findings: list[str] = Field(default_factory=list)
    adapted_insights: list[str] = Field(default_factory=list)
    relevant_risks: list[str] = Field(default_factory=list)
    adapted_recommendations: list[str] = Field(default_factory=list)
    supporting_rationale: str = ""
    traceability_refs: list[str] = Field(default_factory=list)
