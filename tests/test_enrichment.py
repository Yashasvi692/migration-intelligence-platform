import json

from migration_intelligence.services.enrichment import enrich_metadata


class TestMetadataEnrichment:
    def test_no_views_produces_minimal_metadata(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = enrich_metadata(data)
        meta = json.loads(result.metadata_view)
        assert meta["total_observations"] == 0
        assert meta["views_populated"] == 0
        assert "classifications" in meta
        assert "generated_at" in meta

    def test_technology_view_classification(self):
        data = {
            "technology_view": (
                '[{"technology_name": "Java", "technology_category": "programming_language"},'
                ' {"technology_name": "Spring", "technology_category": "framework"}]'
            ),
        }
        result = enrich_metadata(data)
        assert "technology_programming_language" in result.classifications
        assert "technology_framework" in result.classifications
        assert "Java" in result.classifications["technology_programming_language"]
        assert "Spring" in result.classifications["technology_framework"]

    def test_configuration_view_classification(self):
        data = {
            "configuration_view": (
                '[{"key": "server.port", "category": "server"},'
                ' {"key": "db.url", "category": "database"}]'
            ),
        }
        result = enrich_metadata(data)
        assert "configuration_server" in result.classifications
        assert "configuration_database" in result.classifications

    def test_dependency_view_classification(self):
        data = {
            "dependency_view": (
                '[{"source_component": "A", "target_component": "B", "dependency_type": "import"},'
                ' {"source_component": "C", "target_component": "D", "dependency_type": "import"},'
                ' {"source_component": "E", "target_component": "F", "dependency_type": "manifest"}]'
            ),
        }
        result = enrich_metadata(data)
        assert "dependency_import" in result.classifications
        assert "dependency_manifest" in result.classifications

    def test_tags_generated(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}, {"technology_name": "Spring"}]',
            "configuration_view": '[{"key": "server.port"}]',
        }
        result = enrich_metadata(data)
        assert "technology:Java" in result.tags
        assert "technology:Spring" in result.tags
        assert "configuration:server.port" in result.tags

    def test_tags_are_unique_and_sorted(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}, {"technology_name": "Java"}]',
        }
        result = enrich_metadata(data)
        assert result.tags == ["technology:Java"]

    def test_view_summary_includes_confidence_distribution(self):
        data = {
            "technology_view": (
                '[{"technology_name": "A", "confidence": "high"},'
                ' {"technology_name": "B", "confidence": "medium"},'
                ' {"technology_name": "C", "confidence": "high"}]'
            ),
        }
        result = enrich_metadata(data)
        meta = json.loads(result.metadata_view)
        summary = meta["view_summaries"]["technology_view"]
        assert summary["total_observations"] == 3
        assert summary["confidence_distribution"]["high"] == 2
        assert summary["confidence_distribution"]["medium"] == 1

    def test_metadata_contains_generated_at(self):
        data = {"technology_view": '[{"technology_name": "A"}]'}
        result = enrich_metadata(data)
        meta = json.loads(result.metadata_view)
        assert "generated_at" in meta

    def test_empty_view_skipped(self):
        data = {
            "project_id": "550e8400-e29b-41d4-a716-446655440000",
            "technology_view": "",
            "configuration_view": None,
        }
        result = enrich_metadata(data)
        meta = json.loads(result.metadata_view)
        assert meta["total_observations"] == 0
        assert meta["views_populated"] == 0

    def test_context_enriched_with_metadata(self):
        data = {
            "technology_view": '[{"technology_name": "Python", "technology_category": "programming_language", "confidence": "high", "detection_method": "file_extension"}]',
            "dependency_view": '[{"source_component": "Python", "target_component": "Django", "dependency_type": "import"}]',
            "configuration_view": '[{"key": "debug", "category": "app"}]',
        }
        result = enrich_metadata(data)
        meta = json.loads(result.metadata_view)
        assert meta["total_observations"] == 3
        assert meta["views_populated"] == 3
        assert len(meta["classifications"]) >= 2
        assert meta["views_populated"] == 3

    def test_architecture_view_classification(self):
        data = {
            "architecture_view": (
                '[{"observation_type": "service", "name": "Controller"},'
                ' {"observation_type": "service", "name": "Service"},'
                ' {"observation_type": "style", "name": "MVC"}]'
            ),
        }
        result = enrich_metadata(data)
        assert "architecture_service" in result.classifications
        assert "architecture_style" in result.classifications

    def test_metadata_view_is_valid_json(self):
        data = {"technology_view": '[{"technology_name": "A"}]'}
        result = enrich_metadata(data)
        parsed = json.loads(result.metadata_view)
        assert isinstance(parsed, dict)

    def test_invalid_json_ignored(self):
        data = {"technology_view": "not valid json at all"}
        result = enrich_metadata(data)
        meta = json.loads(result.metadata_view)
        assert meta["total_observations"] == 0

    def test_dict_view_parsed_as_single_entry(self):
        data = {
            "technology_view": '{"technology_name": "A", "technology_category": "lang"}'
        }
        result = enrich_metadata(data)
        assert "technology:A" in result.tags

    def test_primitive_json_type_ignored(self):
        data = {"technology_view": '"just a string"'}
        result = enrich_metadata(data)
        meta = json.loads(result.metadata_view)
        assert meta["total_observations"] == 0
