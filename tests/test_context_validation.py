from migration_intelligence.services.validation import (
    VIEW_FIELDS,
    validate_context_schema,
)


class TestContextSchemaValidation:
    def test_valid_context_passes(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = validate_context_schema(data)
        assert result.is_valid is True
        assert result.errors == []

    def test_valid_context_with_view_json_passes(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '["Java", "Spring"]',
            "version_view": '{"java": "11"}',
        }
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_missing_project_id_rejected(self):
        data = {}
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("project_id" in e["message"] for e in result.errors)

    def test_null_project_id_rejected(self):
        data = {"project_id": None}
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("project_id" in e["message"] for e in result.errors)

    def test_invalid_project_id_uuid_rejected(self):
        data = {"project_id": "not-a-uuid"}
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("UUID" in e["message"] for e in result.errors)

    def test_view_must_be_valid_json(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "not valid json",
        }
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("valid JSON" in e["message"] for e in result.errors)

    def test_view_must_be_string(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": 123,
        }
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("string" in e["message"] for e in result.errors)

    def test_view_exceeds_max_length(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "x" * 1_000_001,
        }
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("exceeds maximum length" in e["message"] for e in result.errors)

    def test_all_view_fields_validated(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
        }
        for field in VIEW_FIELDS:
            data[field] = "bad json"
        result = validate_context_schema(data)
        assert result.is_valid is False
        json_errors = [e for e in result.errors if "valid JSON" in e["message"]]
        assert len(json_errors) == len(VIEW_FIELDS)

    def test_mixed_valid_invalid_views(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '["Java"]',
            "version_view": "bad json",
        }
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("version_view" in e["message"] for e in result.errors)

    def test_multiple_errors_reported(self):
        data = {
            "project_id": "bad-uuid",
            "technology_view": "not json",
        }
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert len(result.errors) >= 2

    def test_validation_result_structure(self):
        data = {"project_id": "bad"}
        result = validate_context_schema(data)
        assert result.is_valid is False
        for error in result.errors:
            assert "field" in error
            assert "message" in error
            assert "type" in error

    def test_empty_view_fields_bypass_validation(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": None,
        }
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_short_empty_json_string_is_valid(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "{}",
        }
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_valid_json_array_is_valid(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "dependency_view": '[{"source": "app", "target": "db"}]',
        }
        result = validate_context_schema(data)
        assert result.is_valid is True
