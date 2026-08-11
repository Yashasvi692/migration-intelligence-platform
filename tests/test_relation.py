import json

from migration_intelligence.services.relation import enrich_relationships


class TestRelationshipEnrichment:
    def test_no_views_no_inferred_relationships(self):
        data = {"project_id": "550e8400-e29b-41d4-a716-446655440000"}
        result = enrich_relationships(data)
        assert result.inferred_relationships == []

    def test_version_links_to_technology(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "Java", "version": "11"}]',
        }
        result = enrich_relationships(data)
        assert len(result.inferred_relationships) >= 1
        rel = result.inferred_relationships[0]
        assert rel["source_component"] == "Java"
        assert rel["dependency_type"] == "inferred"
        assert rel["category"] == "version"

    def test_architecture_links_to_technology(self):
        data = {
            "technology_view": '[{"technology_name": "Spring"}]',
            "architecture_view": '[{"name": "Spring", "observation_type": "framework"}]',
        }
        result = enrich_relationships(data)
        assert len(result.inferred_relationships) >= 1
        rel = result.inferred_relationships[0]
        assert "Spring" in rel["source_component"]
        assert rel["category"] == "architecture"

    def test_framework_relationships_inferred(self):
        data = {
            "technology_view": (
                '[{"technology_name": "Python", "technology_category": "programming_language"},'
                ' {"technology_name": "Flask", "technology_category": "framework"}]'
            ),
        }
        result = enrich_relationships(data)
        fw_rels = [
            r for r in result.inferred_relationships if r["category"] != "architecture"
        ]
        assert len(fw_rels) >= 1
        assert any(r["source_component"] == "Python" for r in fw_rels)

    def test_existing_relationships_preserved(self):
        data = {
            "dependency_view": (
                '[{"source_component": "A", "target_component": "B",'
                ' "dependency_type": "import"}]'
            ),
        }
        result = enrich_relationships(data)
        merged = json.loads(result.dependency_view)
        assert any(d["dependency_type"] == "import" for d in merged)

    def test_no_duplicate_inferred_relationships(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "Java", "version": "11"}, {"technology_name": "Java", "version": "11"}]',
        }
        result = enrich_relationships(data)
        assert len(result.inferred_relationships) == 1

    def test_dependency_view_contains_merged_relationships(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "Java", "version": "11"}]',
        }
        result = enrich_relationships(data)
        merged = json.loads(result.dependency_view)
        inferred_in_merged = [
            d for d in merged if d.get("dependency_type") == "inferred"
        ]
        assert len(inferred_in_merged) >= 1

    def test_unknown_tech_in_version_not_linked(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "UnknownTech", "version": "1.0"}]',
        }
        result = enrich_relationships(data)
        version_rels = [
            r for r in result.inferred_relationships if r["category"] == "version"
        ]
        assert len(version_rels) == 0

    def test_relationship_evidence_includes_source(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "Java", "version": "11"}]',
        }
        result = enrich_relationships(data)
        rel = result.inferred_relationships[0]
        assert "Inferred from" in rel["evidence"]

    def test_inferred_relationship_has_low_confidence(self):
        data = {
            "technology_view": (
                '[{"technology_name": "Python", "technology_category": "programming_language"},'
                ' {"technology_name": "Flask", "technology_category": "framework"}]'
            ),
        }
        result = enrich_relationships(data)
        for rel in result.inferred_relationships:
            assert rel["confidence"] in ("low", "medium")

    def test_empty_dependency_view_still_merged(self):
        data = {
            "technology_view": '[{"technology_name": "Java"}]',
            "version_view": '[{"technology_name": "Java", "version": "11"}]',
            "dependency_view": "[]",
        }
        result = enrich_relationships(data)
        merged = json.loads(result.dependency_view)
        assert len(merged) >= 1

    def test_invalid_json_ignored(self):
        data = {"technology_view": "not json"}
        result = enrich_relationships(data)
        assert result.inferred_relationships == []

    def test_dict_view_parsed_gracefully(self):
        data = {"technology_view": '{"technology_name": "A"}'}
        result = enrich_relationships(data)
        assert result.inferred_relationships == []
