from migration_intelligence.services.validation import validate_context_consistency


class TestContextConsistencyValidation:
    def test_no_views_is_consistent(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = validate_context_consistency(data)
        assert result.is_valid is True
        assert result.errors == []

    def test_single_technology_no_issues(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "Java", "technology_category": "programming_language"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_duplicate_technology_names_detected(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "Java"}, {"technology_name": "Java"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert any("Duplicate technology" in e["message"] for e in result.errors)

    def test_duplicate_configuration_keys_detected(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "configuration_view": '[{"key": "port"}, {"key": "port"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert any("Duplicate configuration key" in e["message"] for e in result.errors)

    def test_duplicate_dependency_pairs_detected(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "app"}, {"technology_name": "db"}]',
            "dependency_view": '[{"source_component": "app", "target_component": "db"}, {"source_component": "app", "target_component": "db"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert any("Duplicate dependency" in e["message"] for e in result.errors)

    def test_version_references_unknown_technology(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "UnknownTech", "version": "1.0"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert any("unknown technology" in e["message"].lower() for e in result.errors)

    def test_dependency_source_references_unknown_technology(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "db"}]',
            "dependency_view": '[{"source_component": "UnknownApp", "target_component": "db"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert any("unknown technology" in e["message"].lower() for e in result.errors)

    def test_all_views_consistent(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": (
                '[{"technology_name": "Java"}, {"technology_name": "Spring"}]'
            ),
            "version_view": '[{"technology_name": "Java", "version": "11"}]',
            "dependency_view": '[{"source_component": "Java", "target_component": "Spring"}]',
            "configuration_view": '[{"key": "server.port"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_multiple_errors_reported(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "Java"}, {"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "Ghost", "version": "1.0"}]',
            "configuration_view": '[{"key": "port"}, {"key": "port"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert len(result.errors) >= 2

    def test_validation_result_structure(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "Java"}, {"technology_name": "Java"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        for error in result.errors:
            assert "field" in error
            assert "message" in error
            assert "type" in error

    def test_error_type_is_consistency(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "A"}, {"technology_name": "A"}]',
        }
        result = validate_context_consistency(data)
        assert result.errors[0]["type"] == "consistency"

    def test_null_views_are_skipped(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": None,
            "version_view": None,
            "dependency_view": None,
            "configuration_view": None,
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_empty_string_views_are_skipped(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "",
            "version_view": "",
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_dependency_target_not_checked_against_tech_view(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "app"}]',
            "dependency_view": '[{"source_component": "app", "target_component": "external_db"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_version_with_technology_field_references_existing_tech(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "Python"}]',
            "version_view": '[{"technology": "Python", "version": "3.12"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True
