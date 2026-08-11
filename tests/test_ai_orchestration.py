import pytest
from migration_intelligence.schemas.ai_capability import (
    CapabilityRequest,
    CapabilityResponse,
)
from migration_intelligence.schemas.prompt import PromptTemplate
from migration_intelligence.services.ai_orchestration import (
    AIExecutionService,
    OutputValidator,
    RequestBuilder,
)
from migration_intelligence.services.prompt_manager import (
    PromptRepository,
)
from migration_intelligence.services.providers import MockProvider


class TestRequestBuilder:
    @pytest.fixture
    def builder(self):
        repo = PromptRepository()
        repo.register(
            PromptTemplate(
                name="summarize",
                template="Summarize: {context}",
                variables=["context"],
            )
        )
        return RequestBuilder(repo)

    def test_build_with_prompt(self, builder):
        request = builder.build("summarize", context={"text": "migration data"})
        assert request.capability == "summarize"
        assert "prompt" in request.input_artifacts

    def test_build_without_prompt(self, builder):
        request = builder.build("unknown_cap")
        assert request.capability == "unknown_cap"
        assert request.input_artifacts["context"] == {}

    def test_build_with_evidence(self, builder):
        evidence = [{"knowledge_item_id": "123", "title": "Test"}]
        request = builder.build("summarize", evidence=evidence)
        assert "evidence" in request.input_artifacts


class TestAIExecutionService:
    @pytest.mark.asyncio
    async def test_execute_with_mock_provider(self):
        provider = MockProvider(fixed_response="success")
        service = AIExecutionService(provider)

        request = CapabilityRequest(
            capability="test",
            input_artifacts={"prompt": "Do something"},
        )
        response = await service.execute(request)
        assert response.structured_result.get("result") == "success"
        assert response.validation_status == "pending"

    @pytest.mark.asyncio
    async def test_execute_failure_returns_error(self):
        provider = MockProvider(fixed_response="")
        provider.execute = None

        service = AIExecutionService(provider)
        request = CapabilityRequest(capability="test")

        import types

        async def failing_execute(req):
            raise RuntimeError("Connection failed")

        provider.execute = types.MethodType(failing_execute, provider)

        response = await service.execute(request, retries=1)
        assert response.validation_status == "failed"


class TestOutputValidator:
    def test_validate_json_valid(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            structured_result={"key": "value"},
        )
        result = OutputValidator.validate_json(response)
        assert result.validation_status == "validated"

    def test_validate_json_failed(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            metadata={"error": "fail"},
        )
        result = OutputValidator.validate_json(response)
        assert result.validation_status == "failed"

    def test_validate_schema_all_fields(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            structured_result={"name": "test", "value": 1},
        )
        result = OutputValidator.validate_schema(response, ["name", "value"])
        assert result.validation_status == "validated"

    def test_validate_schema_missing(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            structured_result={"name": "test"},
        )
        result = OutputValidator.validate_schema(response, ["name", "value"])
        assert result.validation_status == "partial"
        assert "value" in result.metadata.get("missing_fields", [])

    def test_repair_json_extracts_object(self):
        text = 'Some text before { "key": "value" } and after'
        result = OutputValidator.repair_json(text)
        assert result is not None
        assert result["key"] == "value"

    def test_repair_json_invalid(self):
        result = OutputValidator.repair_json("no json here")
        assert result is None
