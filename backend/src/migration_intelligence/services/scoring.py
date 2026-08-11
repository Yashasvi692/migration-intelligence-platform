import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ContextScore:
    completeness_score: float
    quality_metrics: dict[str, Any]
    missing_information: list[dict[str, Any]] = field(default_factory=list)


EXPECTED_VIEWS: list[str] = [
    "technology_view",
    "version_view",
    "dependency_view",
    "configuration_view",
    "infrastructure_view",
    "architecture_view",
    "metadata_view",
    "confidence_view",
    "traceability_view",
]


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


def score_context(data: dict[str, Any]) -> ContextScore:
    missing: list[dict[str, Any]] = []
    view_stats: dict[str, Any] = {}
    total_checks = 0
    passed_checks = 0

    populated_views = 0
    for view in EXPECTED_VIEWS:
        entries = _parse_view(data.get(view))
        count = len(entries)
        populated = count > 0
        if populated:
            populated_views += 1
        view_stats[view] = {"present": populated, "count": count}
        total_checks += 1
        if populated:
            passed_checks += 1
        elif view != "confidence_view" and view != "traceability_view":
            missing.append(
                {
                    "item": view,
                    "reason": f"{view} is empty — no data extracted",
                    "severity": "warning",
                }
            )

    tech_view = _parse_view(data.get("technology_view"))
    for t in tech_view:
        name = t.get("technology_name", "")
        if name:
            total_checks += 1
            has_version = bool(t.get("version"))
            has_category = bool(t.get("technology_category"))
            if not has_version:
                passed_checks += 0
                missing.append(
                    {
                        "item": f"technology:{name}",
                        "reason": f"Technology '{name}' has no version information",
                        "severity": "info",
                    }
                )
            else:
                passed_checks += 1
            if has_category:
                passed_checks += 1
            else:
                total_checks += 1

    dep_view = _parse_view(data.get("dependency_view"))
    for d in dep_view:
        src = d.get("source_component", "")
        tgt = d.get("target_component", "")
        if src and tgt:
            total_checks += 1
            if d.get("confidence"):
                passed_checks += 1
            else:
                missing.append(
                    {
                        "item": f"dependency:{src}->{tgt}",
                        "reason": f"Dependency '{src} -> {tgt}' has no confidence level",
                        "severity": "info",
                    }
                )

    ver_view = _parse_view(data.get("version_view"))
    for v in ver_view:
        v_tech = v.get("technology_name", "") or v.get("technology", "")
        if v_tech:
            total_checks += 1
            if v.get("version"):
                passed_checks += 1
            else:
                missing.append(
                    {
                        "item": f"version:{v_tech}",
                        "reason": f"Version entry for '{v_tech}' has no version value",
                        "severity": "warning",
                    }
                )

    cfg_view = _parse_view(data.get("configuration_view"))
    for c in cfg_view:
        key = c.get("key", "")
        if key:
            total_checks += 1
            if c.get("value") is not None:
                passed_checks += 1
            else:
                missing.append(
                    {
                        "item": f"configuration:{key}",
                        "reason": f"Configuration key '{key}' has no value",
                        "severity": "info",
                    }
                )

    overall = round(passed_checks / total_checks, 2) if total_checks > 0 else 0.0

    return ContextScore(
        completeness_score=overall,
        quality_metrics={
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "completeness_score": overall,
            "views_populated": populated_views,
            "total_views": len(EXPECTED_VIEWS),
            "view_stats": view_stats,
        },
        missing_information=missing,
    )
