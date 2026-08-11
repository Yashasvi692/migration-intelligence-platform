import pytest
from migration_intelligence.schemas.ai_capability import CapabilityRequest
from migration_intelligence.schemas.migration_engine import (
    Finding,
    MigrationIntelligenceResult,
    Recommendation,
)
from migration_intelligence.schemas.prompt import PromptTemplate
from migration_intelligence.services.ai_orchestration import (
    AIExecutionService,
    OutputValidator,
    RequestBuilder,
)
from migration_intelligence.services.persona_adaptation import (
    PersonaIntelligenceGenerator,
)
from migration_intelligence.services.prompt_manager import (
    PromptRepository,
)
from migration_intelligence.services.providers import MockProvider
from migration_intelligence.services.safety_controls import (
    AuditLogger,
    HallucinationPrevention,
)


@pytest.mark.asyncio
async def test_ai_workflow_full_pipeline():
    repo = PromptRepository()
    repo.register(
        PromptTemplate(
            name="analyze_migration",
            template="Analyze this: {context}",
            variables=["context"],
        )
    )
    provider = MockProvider(fixed_response='{"recommendation": "Migrate to Python 3"}')
    builder = RequestBuilder(repo)
    execution = AIExecutionService(provider)
    auditor = AuditLogger()

    request = builder.build("analyze_migration", context={"tech": "python2"})
    response = await execution.execute(request)
    response = OutputValidator.validate_json(response)

    auditor.log(
        request.request_id,
        request.capability,
        str(request.input_artifacts),
        response,
    )

    assert response.structured_result is not None
    assert response.validation_status == "validated"
    assert auditor.get_stats()["total_requests"] == 1


@pytest.mark.asyncio
async def test_persona_adaptation_workflow():
    generator = PersonaIntelligenceGenerator()

    intelligence = MigrationIntelligenceResult(
        findings=[
            Finding(finding_id="F01", description="Python 2 detected"),
            Finding(finding_id="F02", description="Django 1.11 detected"),
        ],
        recommendations=[
            Recommendation(
                recommendation_id="R01",
                action="Upgrade to Python 3",
                rationale="EOL risk",
            )
        ],
    )

    result = await generator.generate(intelligence, "exec")
    assert result.persona_id == "exec"
    assert len(result.prioritized_findings) > 0
    assert len(result.adapted_recommendations) > 0
    assert "Executive" in result.adapted_summary


@pytest.mark.asyncio
async def test_hallucination_prevention_pipeline():
    response = CapabilityRequest(
        capability="test",
        input_artifacts={"prompt": "What is this?"},
    )

    from migration_intelligence.schemas.ai_capability import CapabilityResponse

    ai_response = CapabilityResponse(
        request_id=response.request_id,
        capability=response.capability,
        structured_result={"rec": "Use completely unrelated technology"},
    )

    grounded = HallucinationPrevention.ground_response(
        ai_response,
        evidence_context=[{"knowledge_item_id": "e1", "title": "Python Guide"}],
    )

    assert grounded.validation_status in ("validated", "partial")
