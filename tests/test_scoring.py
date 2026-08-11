from migration_intelligence.services.scoring import score_context


class TestContextScoring:
    def test_empty_context_score_is_zero(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = score_context(data)
        assert result.completeness_score == 0.0
        assert result.quality_metrics["total_checks"] > 0

    def test_fully_populated_context_scores_high(self):
        data = {
            "technology_view": '[{"technology_name": "Java", "version": "11", "technology_category": "programming_language"}]',
            "version_view": '[{"technology_name": "Java", "version": "11"}]',
            "dependency_view": '[{"source_component": "A", "target_component": "B", "confidence": "high"}]',
            "configuration_view": '[{"key": "port", "value": "8080"}]',
            "infrastructure_view": "[]",
            "architecture_view": "[]",
            "metadata_view": "[]",
            "confidence_view": None,
            "traceability_view": None,
        }
        result = score_context(data)
        assert result.completeness_score >= 0.5

    def test_missing_technology_version_flagged(self):
        data = {
            "technology_view": '[{"technology_name": "Java", "technology_category": "programming_language"}]',
        }
        result = score_context(data)
        missing_items = [m["item"] for m in result.missing_information]
        assert any("technology:Java" in i for i in missing_items)

    def test_missing_dependency_confidence_flagged(self):
        data = {
            "technology_view": "[]",
            "dependency_view": '[{"source_component": "A", "target_component": "B"}]',
        }
        result = score_context(data)
        missing_items = [m["item"] for m in result.missing_information]
        assert any("dependency:A->B" in i for i in missing_items)

    def test_empty_views_flagged_as_missing(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = score_context(data)
        missing_views = [m["item"] for m in result.missing_information]
        assert "technology_view" in missing_views
        assert "dependency_view" in missing_views

    def test_quality_metrics_contains_checks(self):
        data = {
            "technology_view": '[{"technology_name": "A", "version": "1", "technology_category": "lang"}]',
        }
        result = score_context(data)
        metrics = result.quality_metrics
        assert "total_checks" in metrics
        assert "passed_checks" in metrics
        assert "completeness_score" in metrics
        assert metrics["completeness_score"] == result.completeness_score

    def test_missing_information_includes_reason_and_severity(self):
        data = {}
        result = score_context(data)
        for m in result.missing_information:
            assert "item" in m
            assert "reason" in m
            assert "severity" in m

    def test_configuration_without_value_flagged(self):
        data = {
            "configuration_view": '[{"key": "debug"}]',
        }
        result = score_context(data)
        missing_items = [m["item"] for m in result.missing_information]
        assert any("configuration:debug" in i for i in missing_items)

    def test_version_entry_without_version_flagged(self):
        data = {
            "technology_view": "[]",
            "version_view": '[{"technology_name": "Java"}]',
        }
        result = score_context(data)
        missing_items = [m["item"] for m in result.missing_information]
        assert any("version:Java" in i for i in missing_items)

    def test_score_improves_with_more_data(self):
        empty_data = {}
        full_data = {
            "technology_view": '[{"technology_name": "A", "version": "1", "technology_category": "lang"}]',
            "version_view": '[{"technology_name": "A", "version": "1"}]',
            "dependency_view": '[{"source_component": "A", "target_component": "B", "confidence": "high"}]',
            "configuration_view": '[{"key": "x", "value": "y"}]',
            "infrastructure_view": "[]",
            "architecture_view": '[{"name": "Controller"}]',
            "metadata_view": '[{"key": "k"}]',
            "confidence_view": None,
            "traceability_view": None,
        }
        empty_score = score_context(empty_data).completeness_score
        full_score = score_context(full_data).completeness_score
        assert full_score > empty_score

    def test_views_populated_count(self):
        data = {
            "technology_view": '[{"technology_name": "A"}]',
            "version_view": "[]",
            "dependency_view": "[]",
            "configuration_view": None,
        }
        result = score_context(data)
        assert result.quality_metrics["views_populated"] >= 1
