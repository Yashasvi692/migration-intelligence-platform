from migration_intelligence.services.confidence import assess_confidence


class TestConfidenceAssessment:
    def test_no_views_returns_unknown(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = assess_confidence(data)
        assert result.overall_confidence == "unknown"
        assert result.overall_score == 0.0
        assert result.low_confidence_observations == []

    def test_all_high_confidence_observations(self):
        data = {
            "technology_view": '[{"technology_name": "Java", "confidence": "high"}]',
            "version_view": '[{"technology_name": "Java", "confidence": "high", "version": "11"}]',
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "high"
        assert result.overall_score == 0.9
        assert len(result.low_confidence_observations) == 0

    def test_mixed_confidence_detected(self):
        data = {
            "technology_view": (
                '[{"technology_name": "Java", "confidence": "high"},'
                ' {"technology_name": "UnknownLib", "confidence": "low"}]'
            ),
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "medium"
        assert len(result.low_confidence_observations) == 1

    def test_low_confidence_observations_flagged(self):
        data = {
            "technology_view": '[{"technology_name": "X", "confidence": "low"}]',
            "dependency_view": '[{"source_component": "X", "confidence": "low"}]',
        }
        result = assess_confidence(data)
        assert len(result.low_confidence_observations) == 2
        for obs in result.low_confidence_observations:
            assert obs["confidence"] == "low"

    def test_unknown_confidence_treated_as_low(self):
        data = {
            "technology_view": '[{"technology_name": "X", "confidence": "unknown"}]',
        }
        result = assess_confidence(data)
        assert result.overall_score == 0.0
        assert len(result.low_confidence_observations) == 1

    def test_quality_metrics_total_observations(self):
        data = {
            "technology_view": (
                '[{"technology_name": "A", "confidence": "high"},'
                ' {"technology_name": "B", "confidence": "medium"}]'
            ),
            "version_view": '[{"technology_name": "A", "confidence": "high", "version": "1.0"}]',
        }
        result = assess_confidence(data)
        assert result.quality_metrics["total_observations"] == 3
        assert result.quality_metrics["views_populated"] == 2

    def test_quality_metrics_view_breakdown(self):
        data = {
            "technology_view": '[{"technology_name": "A", "confidence": "high"}]',
            "configuration_view": '[{"key": "port", "confidence": "low"}]',
        }
        result = assess_confidence(data)
        breakdown = result.quality_metrics["view_breakdown"]
        assert "technology_view" in breakdown
        assert breakdown["technology_view"]["total_observations"] == 1
        assert breakdown["configuration_view"]["low_confidence_count"] == 1

    def test_empty_views_skipped(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "",
            "configuration_view": None,
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "unknown"
        assert result.overall_score == 0.0

    def test_overall_score_calculation(self):
        data = {
            "technology_view": (
                '[{"technology_name": "A", "confidence": "high"},'
                ' {"technology_name": "B", "confidence": "low"}]'
            ),
        }
        result = assess_confidence(data)
        expected = round((0.9 + 0.3) / 2, 2)
        assert result.overall_score == expected

    def test_all_confidence_levels_mapped(self):
        data = {
            "technology_view": (
                '[{"technology_name": "A", "confidence": "verified"},'
                ' {"technology_name": "B", "confidence": "high"},'
                ' {"technology_name": "C", "confidence": "medium"},'
                ' {"technology_name": "D", "confidence": "low"},'
                ' {"technology_name": "E", "confidence": "unknown"}]'
            ),
        }
        result = assess_confidence(data)
        assert len(result.low_confidence_observations) == 2

    def test_low_confidence_observation_includes_metadata(self):
        data = {
            "technology_view": (
                '[{"technology_name": "X", "confidence": "low",'
                ' "detection_method": "content_pattern"}]'
            ),
        }
        result = assess_confidence(data)
        obs = result.low_confidence_observations[0]
        assert obs["view"] == "technology_view"
        assert obs["name"] == "X"
        assert obs["confidence"] == "low"
        assert obs["detection_method"] == "content_pattern"

    def test_no_observations_quality_metrics(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = assess_confidence(data)
        assert result.quality_metrics["total_observations"] == 0
        assert result.quality_metrics["views_populated"] == 0
        assert result.quality_metrics["overall_score"] == 0.0

    def test_medium_confidence_score(self):
        data = {
            "technology_view": '[{"technology_name": "A", "confidence": "medium"}]',
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "medium"
        assert result.overall_score == 0.6

    def test_low_confidence_score(self):
        data = {
            "technology_view": '[{"technology_name": "A", "confidence": "low"}]',
        }
        result = assess_confidence(data)
        assert result.overall_confidence == "low"
        assert result.overall_score == 0.3

    def test_dict_view_parsed_as_single_entry(self):
        data = {
            "technology_view": '{"technology_name": "A", "confidence": "high"}',
        }
        result = assess_confidence(data)
        assert result.quality_metrics["total_observations"] == 1
        assert result.overall_score == 0.9
