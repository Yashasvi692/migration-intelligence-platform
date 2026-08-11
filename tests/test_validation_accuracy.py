from migration_intelligence.services.confidence import assess_confidence
from migration_intelligence.services.validation import (
    validate_context_consistency,
    validate_context_schema,
)


class TestSchemaValidationEdgeCases:
    def test_valid_uuid_accepted(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_invalid_uuid_rejected(self):
        data = {"project_id": "not-a-uuid-at-all"}
        result = validate_context_schema(data)
        assert result.is_valid is False

    def test_numeric_project_id_rejected(self):
        data = {"project_id": 12345}
        result = validate_context_schema(data)
        assert result.is_valid is False

    def test_large_valid_json_passes(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "[" + ",".join(f'"{i}"' for i in range(100)) + "]",
        }
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_unicode_in_view_json(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '["Java", "C#", "日本語"]',
        }
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_empty_string_views_bypassed(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "",
        }
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_all_views_as_none_passes(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
        }
        for v in [
            "technology_view",
            "version_view",
            "dependency_view",
            "configuration_view",
            "infrastructure_view",
            "architecture_view",
            "metadata_view",
            "confidence_view",
            "traceability_view",
        ]:
            data[v] = None
        result = validate_context_schema(data)
        assert result.is_valid is True

    def test_whitespace_only_json_rejected(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "   ",
        }
        result = validate_context_schema(data)
        assert result.is_valid is False
        assert any("valid JSON" in e["message"] for e in result.errors)


class TestConsistencyValidationEdgeCases:
    def test_multiple_duplicate_technologies(self):
        data = {
            "technology_view": '[{"technology_name": "A"}, {"technology_name": "B"}, {"technology_name": "A"}, {"technology_name": "B"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False

    def test_version_with_technology_field_matches_existing(self):
        data = {
            "technology_view": '[{"technology_name": "Python"}]',
            "version_view": '[{"technology": "Python", "version": "3.12"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_version_without_tech_name_and_without_technology_field_not_flagged(self):
        data = {
            "technology_view": '[{"technology_name": "Python"}]',
            "version_view": '[{"version": "3.12"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_dependency_source_not_in_tech_view_flagged(self):
        data = {
            "technology_view": '[{"technology_name": "db"}]',
            "dependency_view": '[{"source_component": "UnknownApp", "target_component": "db"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert any("UnknownApp" in e["message"] for e in result.errors)

    def test_no_tech_view_dependency_source_not_in_tech_flagged(self):
        data = {
            "dependency_view": '[{"source_component": "A", "target_component": "B"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        assert any("A" in e["message"] for e in result.errors)

    def test_consistent_all_views(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}, {"technology_name": "Spring"}]',
            "version_view": '[{"technology_name": "Java", "version": "11"}]',
            "dependency_view": '[{"source_component": "Java", "target_component": "Spring"}]',
            "configuration_view": '[{"key": "port"}, {"key": "host"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_empty_view_arrays_consistent(self):
        data = {
            "technology_view": "[]",
            "version_view": "[]",
            "dependency_view": "[]",
            "configuration_view": "[]",
        }
        result = validate_context_consistency(data)
        assert result.is_valid is True

    def test_config_duplicates_only_in_config(self):
        data = {
            "configuration_view": '[{"key": "port"}, {"key": "port"}, {"key": "port"}]',
        }
        result = validate_context_consistency(data)
        assert result.is_valid is False
        port_errors = [e for e in result.errors if "port" in e["message"]]
        assert len(port_errors) == 1


class TestConfidenceEdgeCases:
    def test_empty_views_unknown_confidence(self):
        data = {
            "technology_view": "[]",
            "version_view": "[]",
            "dependency_view": "[]",
            "configuration_view": "[]",
            "architecture_view": None,
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "unknown"
        assert result.overall_score == 0.0

    def test_single_high_confidence_observation(self):
        data = {
            "technology_view": '[{"technology_name": "Java", "confidence": "high"}]',
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "high"
        assert result.overall_score == 0.9

    def test_all_confidence_levels(self):
        data = {
            "technology_view": '[{"technology_name": "A", "confidence": "verified"}, {"technology_name": "B", "confidence": "high"}, {"technology_name": "C", "confidence": "medium"}, {"technology_name": "D", "confidence": "low"}, {"technology_name": "E", "confidence": "unknown"}]',
        }
        result = assess_confidence(data)
        assert result.overall_score == round((1.0 + 0.9 + 0.6 + 0.3 + 0.0) / 5, 2)

    def test_medium_confidence_score_rounded(self):
        data = {
            "technology_view": '[{"technology_name": "A", "confidence": "high"}, {"technology_name": "B", "confidence": "medium"}]',
        }
        result = assess_confidence(data)
        expected = round((0.9 + 0.6) / 2, 2)
        assert result.overall_score == expected

    def test_view_observed_without_confidence_defaults_unknown(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}]',
        }
        result = assess_confidence(data)
        assert result.overall_score == 0.0

    def test_confidence_metrics_have_view_breakdown(self):
        data = {
            "technology_view": '[{"technology_name": "A", "confidence": "high"}]',
            "dependency_view": '[{"source_component": "A", "target_component": "B", "confidence": "low"}]',
        }
        result = assess_confidence(data)
        breakdown = result.quality_metrics.get("view_breakdown", {})
        assert "technology_view" in breakdown
        assert "dependency_view" in breakdown

    def test_low_confidence_observation_detection_method(self):
        data = {
            "technology_view": '[{"technology_name": "X", "confidence": "low", "detection_method": "content_pattern"}]',
        }
        result = assess_confidence(data)
        assert len(result.low_confidence_observations) == 1
        obs = result.low_confidence_observations[0]
        assert obs["detection_method"] == "content_pattern"


class TestCrossValidation:
    def test_invalid_schema_consistency_not_useful(self):
        data = {"project_id": None}
        schema_result = validate_context_schema(data)
        assert schema_result.is_valid is False

    def test_valid_schema_allows_consistency_check(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": '[{"technology_name": "Java"}, {"technology_name": "Java"}]',
        }
        schema_result = validate_context_schema(data)
        consistency_result = validate_context_consistency(data)
        assert schema_result.is_valid is True
        assert consistency_result.is_valid is False

    def test_confidence_handles_malformed_json_gracefully(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "not json",
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "unknown"

    def test_confidence_handles_empty_views_with_some_valid(self):
        data = {
            "technology_view": "[]",
            "dependency_view": "[]",
            "version_view": '[{"technology_name": "Java", "version": "11", "confidence": "high"}]',
        }
        result = assess_confidence(data)
        assert result.quality_metrics["views_populated"] == 1
