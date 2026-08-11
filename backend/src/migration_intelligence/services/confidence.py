from dataclasses import dataclass, field
from typing import Any

CONFIDENCE_MAP: dict[str, float] = {
    "verified": 1.0,
    "high": 0.9,
    "medium": 0.6,
    "low": 0.3,
    "unknown": 0.0,
}

VIEW_OBSERVATION_FIELDS: dict[str, str] = {
    "technology_view": "technology_name",
    "version_view": "technology_name",
    "dependency_view": "source_component",
    "configuration_view": "key",
    "architecture_view": "name",
}


@dataclass
class ConfidenceAssessment:
    overall_confidence: str
    overall_score: float
    low_confidence_observations: list[dict[str, Any]] = field(default_factory=list)
    quality_metrics: dict[str, Any] = field(default_factory=dict)


def _parse_view(view_json: str | None) -> list[dict[str, Any]]:
    if not view_json:
        return []
    import json

    try:
        parsed = json.loads(view_json)
    except (json.JSONDecodeError, ValueError):
        return []
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        return [parsed]
    return []


def _confidence_label(score: float) -> str:
    if score >= 0.9:
        return "high"
    if score >= 0.5:
        return "medium"
    return "low"


def assess_confidence(data: dict[str, Any]) -> ConfidenceAssessment:
    all_scores: list[float] = []
    low_conf_obs: list[dict[str, Any]] = []
    view_metrics: dict[str, Any] = {}

    for view_field, name_field in VIEW_OBSERVATION_FIELDS.items():
        entries = _parse_view(data.get(view_field))
        view_scores: list[float] = []
        view_low: list[dict[str, Any]] = []

        for entry in entries:
            conf = entry.get("confidence", "unknown")
            numeric = CONFIDENCE_MAP.get(conf, 0.0)
            view_scores.append(numeric)
            all_scores.append(numeric)

            if numeric <= 0.3:
                view_low.append(
                    {
                        "view": view_field,
                        "name": entry.get(name_field, ""),
                        "confidence": conf,
                        "detection_method": entry.get("detection_method", "unknown"),
                    }
                )

        if entries:
            avg = sum(view_scores) / len(view_scores)
            view_metrics[view_field] = {
                "total_observations": len(entries),
                "average_confidence": round(avg, 2),
                "confidence_level": _confidence_label(avg),
                "low_confidence_count": len(view_low),
            }
            low_conf_obs.extend(view_low)

    if not all_scores:
        return ConfidenceAssessment(
            overall_confidence="unknown",
            overall_score=0.0,
            low_confidence_observations=[],
            quality_metrics={
                "total_observations": 0,
                "views_populated": 0,
                "overall_score": 0.0,
            },
        )

    overall_score = round(sum(all_scores) / len(all_scores), 2)
    views_populated = sum(
        1 for v in VIEW_OBSERVATION_FIELDS if _parse_view(data.get(v))
    )

    return ConfidenceAssessment(
        overall_confidence=_confidence_label(overall_score),
        overall_score=overall_score,
        low_confidence_observations=low_conf_obs,
        quality_metrics={
            "total_observations": len(all_scores),
            "views_populated": views_populated,
            "overall_score": overall_score,
            "confidence_level": _confidence_label(overall_score),
            "view_breakdown": view_metrics,
        },
    )
