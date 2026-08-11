from migration_intelligence.schemas.ai_capability import (
    CapabilityResponse,
    ProviderResponse,
)
from migration_intelligence.services.safety_controls import (
    AuditLogger,
    HallucinationPrevention,
    ResponseValidator,
)


class TestHallucinationPrevention:
    def test_ground_response_no_evidence(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            structured_result={"rec": "Use Python 3"},
        )
        result = HallucinationPrevention.ground_response(response)
        assert result.validation_status == "requires_review"
        assert "no_evidence_available" in str(result.metadata["grounding"])

    def test_ground_response_with_evidence(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            structured_result={"rec": "Use Python 3"},
        )
        evidence = [{"knowledge_item_id": "e1", "title": "Python 3 Guide"}]
        result = HallucinationPrevention.ground_response(response, evidence)
        assert result.validation_status in ("validated", "partial")

    def test_detect_unsupported_claims(self):
        claims = HallucinationPrevention.detect_unsupported_claims(
            "This system uses COBOL. The recommendation is to migrate to Rust.",
            ["Python 2 is EOL", "Django 1.11 detected"],
        )
        assert len(claims) > 0


class TestResponseValidator:
    def test_check_consistency_no_original(self):
        response = CapabilityResponse(request_id="r1", capability="test")
        issues = ResponseValidator.check_consistency(response)
        assert issues == []

    def test_check_completeness_all_fields(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            structured_result={"name": "test", "desc": "description"},
        )
        missing = ResponseValidator.check_completeness(response, ["name", "desc"])
        assert missing == []

    def test_check_completeness_missing_field(self):
        response = CapabilityResponse(
            request_id="r1",
            capability="test",
            structured_result={"name": "test"},
        )
        missing = ResponseValidator.check_completeness(response, ["name", "desc"])
        assert missing == ["desc"]


class TestAuditLogger:
    def test_log_provider_response(self):
        logger = AuditLogger()
        response = ProviderResponse(
            content="test response",
            model="gpt-4",
            usage={"total_tokens": 100},
        )
        entry = logger.log("req1", "test_cap", "prompt text", response, 150.0)
        assert entry.request_id == "req1"
        assert entry.model == "gpt-4"
        assert entry.duration_ms == 150.0
        assert len(logger._entries) == 1

    def test_log_capability_response(self):
        logger = AuditLogger()
        response = CapabilityResponse(
            request_id="cr1",
            capability="summarize",
            structured_result={"summary": "done"},
            validation_status="validated",
            metadata={
                "model": "mock",
                "provider": "test",
                "usage": {"total_tokens": 50},
            },
        )
        logger.log("cr1", "summarize", "do it", response)
        assert len(logger._entries) == 1

    def test_search_by_capability(self):
        logger = AuditLogger()
        logger.log("r1", "summarize", "p1", ProviderResponse(content="a"))
        logger.log("r2", "analyze", "p2", ProviderResponse(content="b"))
        results = logger.search(capability="summarize")
        assert len(results) == 1
        assert results[0].capability == "summarize"

    def test_get_stats(self):
        logger = AuditLogger()
        logger.log("r1", "a", "p1", ProviderResponse(content="x"))
        logger.log("r2", "b", "p2", ProviderResponse(content="y"))
        stats = logger.get_stats()
        assert stats["total_requests"] == 2
        assert stats["unique_capabilities"] == 2
