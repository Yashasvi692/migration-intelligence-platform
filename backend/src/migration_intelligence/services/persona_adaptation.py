from __future__ import annotations

from migration_intelligence.schemas.migration_engine import (
    MigrationIntelligenceResult,
)
from migration_intelligence.schemas.persona_registry import (
    PersonaAdaptationResult,
    PersonaDefinition,
    PersonaProfile,
)

_EXECUTIVE = PersonaDefinition(
    profile=PersonaProfile(
        persona_id="exec",
        name="Executive",
        role="executive_leadership",
        functional_area="leadership",
        stakeholder_category="strategic",
    ),
    responsibilities=["strategic_planning", "governance"],
    decision_authority=["strategic"],
    technical_expertise="low",
    information_priorities=["risks", "costs", "timeline", "business_impact"],
    communication_preferences={"level_of_detail": "summary", "terminology": "business"},
    adaptation_preferences={"executive_summary": True, "progressive_disclosure": True},
)

_ARCHITECT = PersonaDefinition(
    profile=PersonaProfile(
        persona_id="arch",
        name="Architect",
        role="enterprise_architecture",
        functional_area="architecture",
        stakeholder_category="technical",
    ),
    responsibilities=["architecture_governance", "technology_selection"],
    decision_authority=["architectural"],
    technical_expertise="high",
    information_priorities=["compatibility", "dependencies", "architecture"],
    communication_preferences={
        "level_of_detail": "detailed",
        "terminology": "technical",
    },
    adaptation_preferences={"technical_elaboration": True, "comparative_views": True},
)

_DEVELOPER = PersonaDefinition(
    profile=PersonaProfile(
        persona_id="dev",
        name="Developer",
        role="development",
        functional_area="engineering",
        stakeholder_category="implementation",
    ),
    responsibilities=["implementation", "code_review"],
    decision_authority=["technical_implementation"],
    technical_expertise="high",
    information_priorities=[
        "implementation_details",
        "dependencies",
        "breaking_changes",
    ],
    communication_preferences={
        "level_of_detail": "detailed",
        "terminology": "technical",
    },
    adaptation_preferences={"technical_elaboration": True, "action_oriented": True},
)

_PROJECT_MANAGER = PersonaDefinition(
    profile=PersonaProfile(
        persona_id="pm",
        name="Project Manager",
        role="project_management",
        functional_area="management",
        stakeholder_category="operational",
    ),
    responsibilities=["migration_planning", "project_management"],
    decision_authority=["operational"],
    technical_expertise="medium",
    information_priorities=["timeline", "risks", "dependencies", "resources"],
    communication_preferences={
        "level_of_detail": "moderate",
        "terminology": "balanced",
    },
    adaptation_preferences={"progressive_disclosure": True, "action_oriented": True},
)


class PersonaRegistry:
    def __init__(self):
        self._personas: dict[str, PersonaDefinition] = {}
        self._register_defaults()

    def _register_defaults(self):
        for p in [_EXECUTIVE, _ARCHITECT, _DEVELOPER, _PROJECT_MANAGER]:
            self.register(p)

    def register(self, persona: PersonaDefinition) -> None:
        self._personas[persona.profile.persona_id] = persona

    def get(self, persona_id: str) -> PersonaDefinition | None:
        return self._personas.get(persona_id)

    def list_all(self) -> list[PersonaDefinition]:
        return list(self._personas.values())


class ContentAdaptationEngine:
    def __init__(self, registry: PersonaRegistry | None = None):
        self.registry = registry or PersonaRegistry()

    def adapt_findings(self, findings: list, persona: PersonaDefinition) -> list[str]:
        prioritized = []
        for f in findings:
            description = getattr(f, "description", str(f))
            prioritized.append(description)
        return prioritized[:5] if persona.technical_expertise == "low" else prioritized

    def adapt_recommendations(
        self, recommendations: list, persona: PersonaDefinition
    ) -> list[str]:
        result = []
        for r in recommendations:
            action = getattr(r, "action", str(r))
            if persona.technical_expertise == "low":
                result.append(f"Recommendation: {action}")
            elif persona.technical_expertise == "medium":
                rationale = getattr(r, "rationale", "")
                result.append(f"{action}" + (f" — {rationale}" if rationale else ""))
            else:
                details = getattr(r, "dependencies", [])
                detail_str = f" (depends on: {', '.join(details)})" if details else ""
                result.append(f"{action}{detail_str}")
        return result

    def adapt_risks(self, risks: list, persona: PersonaDefinition) -> list[str]:
        result = []
        for r in risks:
            description = getattr(r, "description", str(r))
            if "priorities" in str(persona.information_priorities):
                result.append(description)
        return result or ["No critical risks identified for this persona."]


class PersonaIntelligenceGenerator:
    def __init__(self, engine: ContentAdaptationEngine | None = None):
        self.engine = engine or ContentAdaptationEngine()

    async def generate(
        self,
        intelligence: MigrationIntelligenceResult,
        persona_id: str,
    ) -> PersonaAdaptationResult:
        persona = self.engine.registry.get(persona_id)
        if persona is None:
            persona = self.engine.registry.get("exec")
        assert persona is not None

        adapted_findings = self.engine.adapt_findings(intelligence.findings, persona)
        adapted_recs = self.engine.adapt_recommendations(
            intelligence.recommendations, persona
        )
        adapted_risks = self.engine.adapt_risks(intelligence.risk_assessments, persona)

        summary_parts = [f"Analysis for {persona.profile.name}"]
        if intelligence.compatibility:
            summary_parts.append(
                "Compatible"
                if intelligence.compatibility.overall_compatible
                else "Compatibility issues detected"
            )
        summary = ". ".join(summary_parts)

        return PersonaAdaptationResult(
            persona_id=persona_id,
            adapted_summary=summary,
            prioritized_findings=adapted_findings,
            adapted_insights=[i.description for i in intelligence.insights],
            relevant_risks=adapted_risks,
            adapted_recommendations=adapted_recs,
            supporting_rationale=(
                f"Based on {len(intelligence.findings)} findings and "
                f"{len(intelligence.recommendations)} recommendations."
            ),
            traceability_refs=[
                str(r.recommendation_id) for r in intelligence.recommendations
            ],
        )
