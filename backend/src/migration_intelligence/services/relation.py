import json
from dataclasses import dataclass, field
from typing import Any

from migration_intelligence.services.discovery import DEPENDENCY_PATTERNS


@dataclass
class RelationshipEnrichmentResult:
    dependency_view: str
    inferred_relationships: list[dict[str, Any]] = field(default_factory=list)


def _parse_view(view_json: str | None) -> list[dict[str, Any]]:
    if not view_json:
        return []
    try:
        parsed = json.loads(view_json)
    except (json.JSONDecodeError, ValueError):
        return []
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        return [parsed]
    return []


def _build_tech_index(
    technology_view: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for t in technology_view:
        name = t.get("technology_name", "")
        if name:
            index[name.lower()] = t
    return index


def _tech_name_matches(tech_name: str, tech_index: dict[str, dict[str, Any]]) -> bool:
    return tech_name.lower() in tech_index


def _infer_version_relationships(
    version_view: list[dict[str, Any]],
    tech_index: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    inferred: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for v in version_view:
        v_tech = v.get("technology_name", "") or v.get("technology", "")
        v_ver = v.get("version", "unknown")
        key = (v_tech.lower(), v_ver)
        if v_tech and _tech_name_matches(v_tech, tech_index) and key not in seen:
            seen.add(key)
            inferred.append(
                {
                    "source_component": v_tech,
                    "target_component": f"{v_tech} v{v_ver}",
                    "dependency_type": "inferred",
                    "category": "version",
                    "confidence": "medium",
                    "version_specifier": v_ver,
                    "source_reference": None,
                    "evidence": f"Inferred from version view: {v_tech} = {v_ver}",
                }
            )
    return inferred


def _infer_architecture_relationships(
    architecture_view: list[dict[str, Any]],
    tech_index: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    inferred: list[dict[str, Any]] = []
    for a in architecture_view:
        name = a.get("name", "")
        obs_type = a.get("observation_type", "")
        if name and _tech_name_matches(name, tech_index):
            inferred.append(
                {
                    "source_component": name,
                    "target_component": f"{obs_type}:{name}",
                    "dependency_type": "inferred",
                    "category": "architecture",
                    "confidence": "medium",
                    "version_specifier": None,
                    "source_reference": None,
                    "evidence": f"Inferred from architecture view: {name} is {obs_type}",
                }
            )
    return inferred


LANGUAGE_TO_DOMAIN: dict[str, str] = {
    "python": "python",
    "java": "java",
    "javascript": "javascript",
    "typescript": "typescript",
}


def _infer_framework_relationships(
    technology_view: list[dict[str, Any]],
    tech_index: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    inferred: list[dict[str, Any]] = []
    tech_by_domain: dict[str, list[str]] = {}

    for t in technology_view:
        t_name = t.get("technology_name", "")
        t_cat = t.get("technology_category", "")
        if t_cat == "programming_language" and t_name:
            domain = LANGUAGE_TO_DOMAIN.get(t_name.lower())
            if domain:
                tech_by_domain.setdefault(domain, []).append(t_name)

    for pattern, (fw_name, fw_cat, fw_domain) in DEPENDENCY_PATTERNS.items():
        if fw_domain in tech_by_domain and _tech_name_matches(fw_name, tech_index):
            for lang in tech_by_domain[fw_domain]:
                if fw_name != lang:
                    inferred.append(
                        {
                            "source_component": lang,
                            "target_component": fw_name,
                            "dependency_type": "inferred",
                            "category": fw_domain,
                            "confidence": "low",
                            "version_specifier": None,
                            "source_reference": None,
                            "evidence": f"Inferred framework relationship: {lang} ecosystem includes {fw_name}",
                        }
                    )
    return inferred


def enrich_relationships(data: dict[str, Any]) -> RelationshipEnrichmentResult:
    technology_view = _parse_view(data.get("technology_view"))
    version_view = _parse_view(data.get("version_view"))
    architecture_view = _parse_view(data.get("architecture_view"))
    existing_dependency_view = _parse_view(data.get("dependency_view"))

    tech_index = _build_tech_index(technology_view)
    inferred: list[dict[str, Any]] = []

    inferred.extend(_infer_version_relationships(version_view, tech_index))
    inferred.extend(_infer_architecture_relationships(architecture_view, tech_index))
    inferred.extend(_infer_framework_relationships(technology_view, tech_index))

    merged = list(existing_dependency_view)
    seen: set[tuple[str, str, str]] = set()
    for d in existing_dependency_view:
        src = d.get("source_component", "")
        tgt = d.get("target_component", "")
        dtype = d.get("dependency_type", "")
        seen.add((src.lower(), tgt.lower(), dtype))

    for rel in inferred:
        key = (
            rel["source_component"].lower(),
            rel["target_component"].lower(),
            rel["dependency_type"],
        )
        if key not in seen:
            seen.add(key)
            merged.append(rel)

    return RelationshipEnrichmentResult(
        dependency_view=json.dumps(merged, indent=2),
        inferred_relationships=inferred,
    )
