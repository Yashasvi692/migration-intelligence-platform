from migration_intelligence.schemas.context import ContextResponse
from migration_intelligence.schemas.evidence import EvidenceRecordCreate
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.schemas.project import ProjectCreate, ProjectResponse
from migration_intelligence.utils.validation import (
    ValidationResult,
    require_at_least_one_reference,
    require_reference,
    require_valid_uuid,
    validate_business_rules,
    validate_entity,
    validate_relationships,
    validate_serialization,
)


class TestEntityValidation:
    def test_valid_project_create(self):
        data = {"name": "Legacy Migration"}
        result = validate_entity(ProjectCreate, data)
        assert result.is_valid is True
        assert result.errors == []

    def test_invalid_project_missing_required_field(self):
        data = {}
        result = validate_entity(ProjectCreate, data)
        assert result.is_valid is False
        assert any("name" in str(e["field"]) for e in result.errors)

    def test_invalid_project_empty_name(self):
        data = {"name": ""}
        result = validate_entity(ProjectCreate, data)
        assert result.is_valid is False

    def test_invalid_project_wrong_type(self):
        data = {"name": 123}
        result = validate_entity(ProjectCreate, data)
        assert result.is_valid is False

    def test_validation_reusable_across_entity_types(self):
        project_result = validate_entity(ProjectCreate, {"name": "Test"})
        assert project_result.is_valid is True

        knowledge_data = {
            "title": "Java 11 Migration Guide",
            "knowledge_category": "technology",
        }
        knowledge_result = validate_entity(KnowledgeItemCreate, knowledge_data)
        assert knowledge_result.is_valid is True

        evidence_data = {
            "source_type": "documentation",
            "source_identifier": "DOC-001",
            "source_title": "Official Guide",
        }
        evidence_result = validate_entity(EvidenceRecordCreate, evidence_data)
        assert evidence_result.is_valid is True

    def test_multiple_validation_errors(self):
        data = {"name": "a" * 256}
        result = validate_entity(ProjectCreate, data)
        assert result.is_valid is False
        assert len(result.errors) >= 1

    def test_validation_returns_error_details(self):
        data = {"name": ""}
        result = validate_entity(ProjectCreate, data)
        assert result.is_valid is False
        assert len(result.errors) > 0
        error = result.errors[0]
        assert "field" in error
        assert "message" in error
        assert "type" in error

    def test_validation_invalid_enum_value(self):
        data = {
            "title": "Test",
            "knowledge_category": "invalid_category",
        }
        result = validate_entity(KnowledgeItemCreate, data)
        assert result.is_valid is False

    def test_validation_result_structure(self):
        result = ValidationResult(is_valid=True)
        assert result.is_valid is True
        assert result.errors == []
        assert result.warnings == []


def _require_completed_at(data: dict) -> str | None:
    if data.get("status") == "completed" and data.get("completed_at") is None:
        return "completed_at is required when status is completed"
    return None


def _require_confidence_when_validated(data: dict) -> str | None:
    if (
        data.get("validation_status") == "validated"
        and data.get("confidence_score") is None
    ):
        return "confidence_score is required when validation_status is validated"
    return None


def _always_pass(_data: dict) -> str | None:
    return None


class TestBusinessRuleValidation:
    def test_all_rules_pass(self):
        data = {"status": "active", "name": "Test"}
        result = validate_business_rules(data, [_always_pass])
        assert result.is_valid is True

    def test_single_rule_fails(self):
        data = {"status": "completed", "completed_at": None}
        result = validate_business_rules(data, [_require_completed_at])
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert (
            result.errors[0]["message"]
            == "completed_at is required when status is completed"
        )

    def test_multiple_rules_all_fail(self):
        data = {
            "status": "completed",
            "completed_at": None,
            "validation_status": "validated",
            "confidence_score": None,
        }
        result = validate_business_rules(
            data,
            [_require_completed_at, _require_confidence_when_validated],
        )
        assert result.is_valid is False
        assert len(result.errors) == 2

    def test_mixed_rules_partial_fail(self):
        data = {
            "status": "completed",
            "completed_at": "2024-01-01",
            "validation_status": "validated",
            "confidence_score": None,
        }
        result = validate_business_rules(
            data,
            [_require_completed_at, _require_confidence_when_validated],
        )
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert "confidence_score" in result.errors[0]["message"]

    def test_empty_rules_list(self):
        data = {"name": "Test"}
        result = validate_business_rules(data, [])
        assert result.is_valid is True

    def test_reusable_across_different_data(self):
        project_data = {"status": "completed", "completed_at": None}
        knowledge_data = {"validation_status": "validated", "confidence_score": None}

        project_result = validate_business_rules(project_data, [_require_completed_at])
        knowledge_result = validate_business_rules(
            knowledge_data, [_require_confidence_when_validated]
        )

        assert project_result.is_valid is False
        assert knowledge_result.is_valid is False

    def test_business_rule_error_type(self):
        data = {"status": "completed", "completed_at": None}
        result = validate_business_rules(data, [_require_completed_at])
        assert result.errors[0]["type"] == "business_rule"


class TestRelationshipValidation:
    def test_require_reference_present(self):
        data = {"project_id": "some-uuid"}
        result = validate_business_rules(data, [require_reference("project_id")])
        assert result.is_valid is True

    def test_require_reference_missing(self):
        data = {}
        result = validate_business_rules(data, [require_reference("project_id")])
        assert result.is_valid is False
        assert "project_id" in result.errors[0]["message"]

    def test_require_reference_none(self):
        data = {"project_id": None}
        result = validate_business_rules(data, [require_reference("project_id")])
        assert result.is_valid is False

    def test_require_valid_uuid_valid(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = validate_business_rules(data, [require_valid_uuid("project_id")])
        assert result.is_valid is True

    def test_require_valid_uuid_invalid_string(self):
        data = {"project_id": "not-a-uuid"}
        result = validate_business_rules(data, [require_valid_uuid("project_id")])
        assert result.is_valid is False
        assert "UUID" in result.errors[0]["message"]

    def test_require_valid_uuid_none(self):
        data = {"project_id": None}
        result = validate_business_rules(data, [require_valid_uuid("project_id")])
        assert result.is_valid is True

    def test_require_at_least_one_reference_all_present(self):
        data = {
            "knowledge_item_id": "550e8400-e29b-41d4-a716-446655440000",
            "project_id": "550e8400-e29b-41d4-a716-446655440001",
        }
        result = validate_business_rules(
            data,
            [require_at_least_one_reference(["knowledge_item_id", "project_id"])],
        )
        assert result.is_valid is True

    def test_require_at_least_one_reference_one_present(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = validate_business_rules(
            data,
            [require_at_least_one_reference(["knowledge_item_id", "project_id"])],
        )
        assert result.is_valid is True

    def test_require_at_least_one_reference_none_present(self):
        data = {}
        result = validate_business_rules(
            data,
            [require_at_least_one_reference(["knowledge_item_id", "project_id"])],
        )
        assert result.is_valid is False
        assert "At least one" in result.errors[0]["message"]

    def test_require_at_least_one_reference_all_none(self):
        data = {"knowledge_item_id": None, "project_id": None}
        result = validate_business_rules(
            data,
            [require_at_least_one_reference(["knowledge_item_id", "project_id"])],
        )
        assert result.is_valid is False

    def test_validate_relationships_delegates_correctly(self):
        data = {"project_id": None}
        result = validate_relationships(data, [require_reference("project_id")])
        assert result.is_valid is False
        assert result.errors[0]["type"] == "business_rule"

    def test_relationship_validators_reusable_across_entity_types(self):
        context_data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        evidence_data = {"source_title": "test"}
        migration_data = {}
        rules = [require_reference("project_id")]

        assert validate_business_rules(context_data, rules).is_valid is True
        assert validate_business_rules(evidence_data, rules).is_valid is False
        assert validate_business_rules(migration_data, rules).is_valid is False


class TestSerializationValidation:
    def test_valid_dict_serialization(self):
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "name": "Test Project",
            "objective": None,
            "current_technology": None,
            "target_technology": None,
            "current_version": None,
            "target_version": None,
            "status": "created",
            "priority": None,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "completed_at": None,
        }
        result = validate_serialization(ProjectResponse, data)
        assert result.is_valid is True

    def test_valid_object_serialization(self):
        obj = type(
            "ORMObject",
            (),
            {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Test",
                "objective": None,
                "current_technology": None,
                "target_technology": None,
                "current_version": None,
                "target_version": None,
                "status": "created",
                "priority": None,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
                "completed_at": None,
            },
        )()
        result = validate_serialization(ProjectResponse, obj)
        assert result.is_valid is True

    def test_invalid_serialization_missing_required_id(self):
        data = {
            "name": "Test",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        result = validate_serialization(ProjectResponse, data)
        assert result.is_valid is False

    def test_invalid_serialization_missing_timestamps(self):
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "name": "Test",
            "status": "created",
        }
        result = validate_serialization(ProjectResponse, data)
        assert result.is_valid is False
        assert len(result.errors) >= 2

    def test_invalid_serialization_wrong_type(self):
        data = {
            "id": 123,
            "name": "Test",
            "status": "created",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        result = validate_serialization(ProjectResponse, data)
        assert result.is_valid is False

    def test_serialization_error_type(self):
        data = {
            "name": "Test",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        result = validate_serialization(ProjectResponse, data)
        assert result.errors[0]["type"] == "serialization"

    def test_serialization_reusable_across_response_schemas(self):
        project_data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "name": "Test",
            "objective": None,
            "current_technology": None,
            "target_technology": None,
            "current_version": None,
            "target_version": None,
            "status": "created",
            "priority": None,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "completed_at": None,
        }
        context_data = {
            "id": "550e8400-e29b-41d4-a716-446655440001",
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "project_view": None,
            "technology_view": None,
            "version_view": None,
            "dependency_view": None,
            "configuration_view": None,
            "infrastructure_view": None,
            "architecture_view": None,
            "metadata_view": None,
            "confidence_view": None,
            "traceability_view": None,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        assert validate_serialization(ProjectResponse, project_data).is_valid is True
        assert validate_serialization(ContextResponse, context_data).is_valid is True
