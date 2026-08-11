import pytest
from migration_intelligence.schemas.migration_engine import (
    Finding,
    Insight,
    MigrationIntelligenceResult,
    Recommendation,
    RiskAssessment,
)
from migration_intelligence.schemas.persona_registry import PersonaDefinition
from migration_intelligence.services.persona_adaptation import (
    ContentAdaptationEngine,
    PersonaIntelligenceGenerator,
    PersonaRegistry,
)


class TestPersonaRegistry:
    def test_has_defaults(self):
        registry = PersonaRegistry()
        personas = registry.list_all()
        assert len(personas) == 4

    def test_get_by_id(self):
        registry = PersonaRegistry()
        exec_p = registry.get("exec")
        assert exec_p is not None
        assert exec_p.profile.name == "Executive"
        assert registry.get("nonexistent") is None

    def test_register_custom(self):
        registry = PersonaRegistry()
        from migration_intelligence.schemas.persona_registry import (
            PersonaProfile,
        )

        custom = PersonaDefinition(
            profile=PersonaProfile(persona_id="custom", name="Custom", role="analyst")
        )
        registry.register(custom)
        assert registry.get("custom") is not None


class TestContentAdaptationEngine:
    @pytest.fixture
    def engine(self):
        return ContentAdaptationEngine()

    def test_adapt_findings_executive(self, engine):
        findings = [
            Finding(finding_id="F01", description="Python 2 detected"),
            Finding(finding_id="F02", description="Django 1.11 in use"),
        ]
        exec_p = engine.registry.get("exec")
        result = engine.adapt_findings(findings, exec_p)
        assert len(result) <= 5

    def test_adapt_findings_architect(self, engine):
        findings = [
            Finding(finding_id="F01", description="Python 2 detected"),
            Finding(finding_id="F02", description="Django 1.11 in use"),
        ]
        arch_p = engine.registry.get("arch")
        result = engine.adapt_findings(findings, arch_p)
        assert len(result) == 2

    def test_adapt_recommendations(self, engine):
        recs = [
            Recommendation(
                recommendation_id="R01",
                action="Migrate to Python 3",
                rationale="Python 2 is EOL",
                dependencies=["runtime"],
            )
        ]
        dev_p = engine.registry.get("dev")
        result = engine.adapt_recommendations(recs, dev_p)
        assert len(result) == 1
        assert "runtime" in result[0]


class TestPersonaIntelligenceGenerator:
    @pytest.mark.asyncio
    async def test_generate_for_executive(self):
        generator = PersonaIntelligenceGenerator()
        intelligence = MigrationIntelligenceResult(
            findings=[
                Finding(finding_id="F01", description="Python 2 detected"),
            ],
            insights=[Insight(insight_id="I01", description="Migration needed")],
            recommendations=[
                Recommendation(
                    recommendation_id="R01",
                    action="Migrate to Python 3",
                    rationale="EOL risk",
                )
            ],
            risk_assessments=[
                RiskAssessment(
                    risk_id="R01",
                    description="EOL risk",
                    likelihood="high",
                    impact="high",
                )
            ],
        )
        result = await generator.generate(intelligence, "exec")
        assert result.persona_id == "exec"
        assert len(result.prioritized_findings) >= 1
        assert len(result.adapted_recommendations) >= 1

    @pytest.mark.asyncio
    async def test_generate_falls_back_to_exec(self):
        generator = PersonaIntelligenceGenerator()
        intelligence = MigrationIntelligenceResult()
        result = await generator.generate(intelligence, "nonexistent")
        assert result.persona_id == "nonexistent"
        assert result.adapted_summary is not None
