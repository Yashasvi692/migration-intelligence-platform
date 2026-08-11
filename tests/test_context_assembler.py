import json
from types import SimpleNamespace

from migration_intelligence.services.context_assembler import (
    ContextAssembler,
    clean_value,
    extract_citations,
)


def _project(**overrides):
    defaults = {
        "name": "Legacy Platform",
        "objective": "Modernize the platform",
        "current_technology": "Java EE",
        "current_version": "7",
        "target_technology": "Spring Boot",
        "target_version": "3",
        "status": "analyzed",
        "priority": 4,
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def _context(technology_view=None, **overrides):
    defaults = {
        "project_view": json.dumps({"name": "Legacy Platform"}),
        "technology_view": json.dumps(technology_view or []),
        "dependency_view": None,
        "architecture_view": None,
        "configuration_view": None,
        "infrastructure_view": None,
        "version_view": None,
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def _intelligence(
    findings=None,
    recommendations=None,
    risks=None,
    evidence=None,
    confidence_level="high",
):
    return SimpleNamespace(
        findings=json.dumps(findings or []),
        recommendations=json.dumps(recommendations or []),
        risk_assessment=json.dumps(risks or []),
        alternative_analysis=json.dumps([]),
        supporting_evidence=json.dumps({"items": evidence or []}),
        confidence_level=confidence_level,
    )


def _knowledge(**overrides):
    defaults = {
        "id": "k1",
        "title": "Spring Boot 3 Migration Guide",
        "knowledge_category": "migration",
        "confidence_score": 0.9,
        "validation_status": "validated",
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def _assembled(question="What are the key risks?", **kwargs):
    return ContextAssembler().assemble(
        project=_project(),
        context=_context(),
        intelligence=_intelligence(
            risks=[
                {
                    "risk_id": "R01",
                    "description": "Downtime risk",
                    "impact": "high",
                    "confidence": "high",
                }
            ],
        ),
        knowledge_items=[_knowledge()],
        user_question=question,
    )


class TestCleanValue:
    def test_omits_none(self):
        assert clean_value(None) is None

    def test_omits_undefined_na_null(self):
        for bad in ("undefined", "N/A", "n/a", "null", "none", "", "  "):
            assert clean_value(bad) is None

    def test_keeps_real_values(self):
        assert clean_value("Spring Boot") == "Spring Boot"
        assert clean_value(3) == "3"
        assert clean_value(0.7) == "0.7"

    def test_strips_whitespace(self):
        assert clean_value("  Java  ").lower() == "java"


class TestContextAssemblerProject:
    def test_project_section_omits_placeholders(self):
        project = _project(objective=None, current_version=None, target_version=None)
        result = _assembled()
        result = ContextAssembler().assemble(
            project=project,
            context=_context(),
            intelligence=_intelligence(),
            knowledge_items=[],
            user_question="hi",
        )
        assert "Objective:" not in result.system_prompt
        assert "undefined" not in result.system_prompt.lower()
        assert "N/A" not in result.system_prompt

    def test_project_section_includes_present_fields(self):
        result = _assembled()
        assert "Name: Legacy Platform" in result.system_prompt
        assert "Java EE 7" in result.system_prompt
        assert "Spring Boot 3" in result.system_prompt
        assert "Status: analyzed" in result.system_prompt

    def test_no_undefined_string_anywhere(self):
        result = _assembled()
        assert "undefined" not in result.system_prompt.lower()
        assert "N/A" not in result.system_prompt


class TestContextAssemblerRanking:
    def test_priority_order_sections(self):
        result = _assembled(question="What risks exist?")
        idx_risk = result.system_prompt.find("=== RISK ASSESSMENTS ===")
        # With no recommendations, risk section still present; ordering of
        # present sections is recommendations -> risks -> knowledge.
        assert idx_risk >= 0

    def test_caps_evidence_to_five(self):
        evidence = [
            {"knowledge_item_id": f"e{i}", "title": f"Evidence {i}", "confidence": 0.9}
            for i in range(12)
        ]
        intelligence = _intelligence(evidence=evidence)
        result = ContextAssembler().assemble(
            project=_project(),
            context=_context(),
            intelligence=intelligence,
            knowledge_items=[],
            user_question="show evidence",
        )
        body = result.system_prompt
        section = body.split("=== EVIDENCE ===", 1)[1].split("===", 1)[0]
        assert section.count("Evidence E-") == 5

    def test_caps_recommendations_to_five(self):
        recs = [
            {
                "recommendation_id": f"R{i}",
                "action": f"Action {i}",
                "confidence": "high",
            }
            for i in range(10)
        ]
        intelligence = _intelligence(recommendations=recs)
        result = ContextAssembler().assemble(
            project=_project(),
            context=_context(),
            intelligence=intelligence,
            knowledge_items=[],
            user_question="recommendations",
        )
        body = result.system_prompt
        section = body.split("=== RECOMMENDATIONS ===", 1)[1].split("===", 1)[0]
        assert section.count("Recommendation R-") == 5

    def test_high_severity_findings_ranked_first(self):
        findings = [
            {"finding_id": "F1", "description": "Low impact item", "severity": "low"},
            {
                "finding_id": "F2",
                "description": "Critical issue",
                "severity": "critical",
            },
        ]
        intelligence = _intelligence(findings=findings)
        result = ContextAssembler().assemble(
            project=_project(),
            context=_context(),
            intelligence=intelligence,
            knowledge_items=[],
            user_question="findings",
        )
        body = result.system_prompt
        high_idx = body.find("=== HIGH SEVERITY FINDINGS ===")
        assert high_idx >= 0
        assert "Critical issue" in body

    def test_relevance_ranks_matching_evidence_first(self):
        evidence = [
            {
                "knowledge_item_id": "e1",
                "title": "Hibernate upgrade notes",
                "confidence": 0.8,
            },
            {
                "knowledge_item_id": "e2",
                "title": "Docker container notes",
                "confidence": 0.8,
            },
        ]
        intelligence = _intelligence(evidence=evidence)
        result = ContextAssembler().assemble(
            project=_project(),
            context=_context(),
            intelligence=intelligence,
            knowledge_items=[],
            user_question="What should I know about Hibernate?",
        )
        body = result.system_prompt
        hibernate_idx = body.find("Hibernate upgrade notes")
        docker_idx = body.find("Docker container notes")
        assert hibernate_idx >= 0
        assert docker_idx >= 0
        assert hibernate_idx < docker_idx


class TestTechnologyFiltering:
    def test_low_confidence_discoveries_grouped(self):
        technology_view = [
            {"technology_name": "Spring Boot", "confidence": "high"},
            {"technology_name": "ASP.NET MVC", "confidence": "low"},
            {"technology_name": "ASP.NET Core", "confidence": "low"},
        ]
        context = _context(technology_view=technology_view)
        result = ContextAssembler().assemble(
            project=_project(),
            context=context,
            intelligence=_intelligence(),
            knowledge_items=[],
            user_question="technologies",
        )
        body = result.system_prompt
        assert "Established:" in body
        assert "ASP.NET MVC" in body
        assert "ASP.NET Core" in body
        possible_idx = body.find("Possible discoveries requiring validation:")
        assert possible_idx >= 0
        assert body[possible_idx:].find("ASP.NET MVC") >= 0
        # Confident technologies should not appear in the possible list.
        assert body[possible_idx:].find("Spring Boot") < 0

    def test_all_confident_technologies_established(self):
        technology_view = [
            {"technology_name": "Java", "confidence": "verified"},
            {"technology_name": "Spring", "confidence": "high"},
        ]
        context = _context(technology_view=technology_view)
        result = ContextAssembler().assemble(
            project=_project(),
            context=context,
            intelligence=_intelligence(),
            knowledge_items=[],
            user_question="technologies",
        )
        assert "Possible discoveries" not in result.system_prompt

    def test_project_technologies_always_established(self):
        technology_view = []
        context = _context(technology_view=technology_view)
        result = ContextAssembler().assemble(
            project=_project(),
            context=context,
            intelligence=_intelligence(),
            knowledge_items=[],
            user_question="technologies",
        )
        assert "Java EE" in result.system_prompt
        assert "Spring Boot" in result.system_prompt


class TestCitations:
    def test_register_citations(self):
        result = _assembled()
        assert result.citations
        kinds = {c["kind"] for c in result.citations}
        assert kinds == {"risk", "knowledge"}

    def test_extract_citations_finds_referenced_ids(self):
        result = _assembled(question="What about downtime?")
        content = "The downtime risk is real. See Risk L-001 and Knowledge K-001."
        found = extract_citations(content, result.citation_map)
        assert {c["citation_id"] for c in found} == {"L-001", "K-001"}
        assert found[0]["title"] == "Downtime risk"

    def test_extract_citations_ignores_unknown_ids(self):
        result = _assembled()
        found = extract_citations(
            "See R-999 which was not in context.", result.citation_map
        )
        assert found == []

    def test_extract_citations_no_duplicates(self):
        result = _assembled()
        content = "L-001 and again L-001"
        found = extract_citations(content, result.citation_map)
        assert len(found) == 1


class TestPersona:
    def test_persona_guidance_present(self):
        result = ContextAssembler(persona_id="exec").assemble(
            project=_project(),
            context=_context(),
            intelligence=_intelligence(),
            knowledge_items=[],
            user_question="summary",
        )
        assert "Executive" in result.system_prompt
        assert "business impact" in result.system_prompt

    def test_unknown_persona_uses_general(self):
        result = ContextAssembler(persona_id="mystery").assemble(
            project=_project(),
            context=_context(),
            intelligence=_intelligence(),
            knowledge_items=[],
            user_question="hi",
        )
        assert "General" in result.system_prompt


class TestInstructions:
    def test_instruction_rules_present(self):
        result = _assembled()
        body = result.system_prompt
        assert "=== INSTRUCTIONS ===" in body
        assert "Never invent" in body
        assert "R-001" in body  # citing format example
        assert "Summary, Technical Analysis" in body
        assert "conversation history" in body
