import json
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class EnrichmentResult:
    metadata_view: str
    classifications: dict[str, list[str]] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)


VIEW_OBSERVATION_FIELDS: dict[str, str] = {
    "technology_view": "technology_name",
    "version_view": "technology_name",
    "dependency_view": "source_component",
    "configuration_view": "key",
    "architecture_view": "name",
}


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


def _classify_entities(
    entries: list[dict[str, Any]], view_field: str
) -> dict[str, list[str]]:
    classifications: dict[str, list[str]] = {}
    if view_field == "technology_view":
        tech_by_cat: dict[str, list[str]] = {}
        for e in entries:
            cat = e.get("technology_category", "unknown")
            name = e.get("technology_name", "")
            if name:
                tech_by_cat.setdefault(cat, []).append(name)
        for cat, names in tech_by_cat.items():
            classifications[f"technology_{cat}"] = names
    elif view_field == "configuration_view":
        config_by_cat: dict[str, list[str]] = {}
        for e in entries:
            cat = e.get("category", "unknown")
            key = e.get("key", "")
            if key:
                config_by_cat.setdefault(cat, []).append(key)
        for cat, keys in config_by_cat.items():
            classifications[f"configuration_{cat}"] = keys
    elif view_field == "dependency_view":
        dep_types = Counter(e.get("dependency_type", "unknown") for e in entries)
        for dtype, count in dep_types.items():
            classifications[f"dependency_{dtype}"] = [str(count)]
    elif view_field == "architecture_view":
        arch_types = Counter(e.get("observation_type", "unknown") for e in entries)
        for atype, count in arch_types.items():
            classifications[f"architecture_{atype}"] = [str(count)]
    return classifications


def _generate_tags(
    entries: list[dict[str, Any]],
    view_field: str,
    name_field: str,
) -> list[str]:
    tags: list[str] = []
    for e in entries:
        name = e.get(name_field, "")
        if name:
            tags.append(f"{view_field.split('_')[0]}:{name}")
    return tags


def enrich_metadata(data: dict[str, Any]) -> EnrichmentResult:
    all_classifications: dict[str, list[str]] = {}
    all_tags: list[str] = []
    view_summaries: dict[str, Any] = {}

    for view_field, name_field in VIEW_OBSERVATION_FIELDS.items():
        entries = _parse_view(data.get(view_field))
        if not entries:
            view_summaries[view_field] = {"total_observations": 0}
            continue

        cls = _classify_entities(entries, view_field)
        for k, v in cls.items():
            all_classifications.setdefault(k, []).extend(v)

        tags = _generate_tags(entries, view_field, name_field)
        all_tags.extend(tags)

        conf_counts = Counter(e.get("confidence", "unknown") for e in entries)
        view_summaries[view_field] = {
            "total_observations": len(entries),
            "confidence_distribution": dict(conf_counts),
        }

    all_tags = sorted(set(all_tags))

    metadata: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_observations": sum(
            s["total_observations"] for s in view_summaries.values()
        ),
        "views_populated": sum(
            1 for s in view_summaries.values() if s["total_observations"] > 0
        ),
        "view_summaries": view_summaries,
        "classifications": all_classifications,
    }

    return EnrichmentResult(
        metadata_view=json.dumps(metadata, indent=2),
        classifications=all_classifications,
        tags=all_tags,
    )
