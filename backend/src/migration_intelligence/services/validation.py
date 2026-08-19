import json
import uuid
from typing import Any

from migration_intelligence.utils.validation import (
    BusinessRule,
    ValidationResult,
    validate_business_rules,
)

VIEW_FIELDS: list[str] = [
    "project_view",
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

MAX_VIEW_LENGTH = 1_000_000

MIN_VIEW_LENGTH_FOR_DETECTION = 2


def _require_project_id(data: dict[str, Any]) -> str | None:
    pid = data.get("project_id")
    if pid is None:
        return "project_id is required"
    return None


def _require_valid_project_id(data: dict[str, Any]) -> str | None:
    pid = data.get("project_id")
    if pid is not None:
        try:
            uuid.UUID(str(pid))
        except (ValueError, TypeError, AttributeError):
            return "project_id must be a valid UUID"
    return None


def _validate_view_json(data: dict[str, Any], field: str) -> str | None:
    value = data.get(field)
    if value is not None:
        if not isinstance(value, str):
            return f"{field} must be a string"
        if len(value) > MAX_VIEW_LENGTH:
            return f"{field} exceeds maximum length of {MAX_VIEW_LENGTH} characters"
        if len(value) >= MIN_VIEW_LENGTH_FOR_DETECTION:
            try:
                json.loads(value)
            except (json.JSONDecodeError, ValueError):
                return f"{field} must be valid JSON if provided"
    return None


def _view_json_rule(field: str) -> BusinessRule:
    def rule(data: dict[str, Any]) -> str | None:
        return _validate_view_json(data, field)

    return rule


def validate_context_schema(data: dict[str, Any]) -> ValidationResult:
    rules: list[BusinessRule] = [
        _require_project_id,
        _require_valid_project_id,
    ]

    for field in VIEW_FIELDS:
        rules.append(_view_json_rule(field))

    return validate_business_rules(data, rules)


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


def _deduplicate_errors(
    errors: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for err in errors:
        key = f"{err.get('field', [])}:{err.get('message', '')}"
        if key not in seen:
            seen.add(key)
            result.append(err)
    return result


def validate_context_consistency(data: dict[str, Any]) -> ValidationResult:
    errors: list[dict[str, Any]] = []

    technology_view = _parse_view(data.get("technology_view"))
    version_view = _parse_view(data.get("version_view"))
    dependency_view = _parse_view(data.get("dependency_view"))
    configuration_view = _parse_view(data.get("configuration_view"))

    tech_names: list[str] = [
        t.get("technology_name", "")
        for t in technology_view
        if t.get("technology_name")
    ]

    seen_techs: set[str] = set()
    for t in technology_view:
        name = t.get("technology_name", "")
        if name and name in seen_techs:
            errors.append(
                {
                    "field": ["technology_view"],
                    "message": f"Duplicate technology: {name}",
                    "type": "consistency",
                }
            )
        if name:
            seen_techs.add(name)

    seen_config_keys: set[str] = set()
    for c in configuration_view:
        key = c.get("key", "")
        if key and key in seen_config_keys:
            errors.append(
                {
                    "field": ["configuration_view"],
                    "message": f"Duplicate configuration key: {key}",
                    "type": "consistency",
                }
            )
        if key:
            seen_config_keys.add(key)

    for v in version_view:
        v_tech = v.get("technology_name", "") or v.get("technology", "")
        if v_tech and v_tech not in tech_names:
            errors.append(
                {
                    "field": ["version_view"],
                    "message": f"Version references unknown technology: {v_tech}",
                    "type": "consistency",
                }
            )

    seen_dep_pairs: set[tuple[str, str]] = set()
    for d in dependency_view:
        src = d.get("source_component", "")
        tgt = d.get("target_component", "")
        pair = (src, tgt)
        if src and tgt:
            if pair in seen_dep_pairs:
                errors.append(
                    {
                        "field": ["dependency_view"],
                        "message": f"Duplicate dependency: {src} -> {tgt}",
                        "type": "consistency",
                    }
                )
            seen_dep_pairs.add(pair)
            if src and src not in tech_names:
                errors.append(
                    {
                        "field": ["dependency_view"],
                        "message": (
                            f"Dependency source references unknown technology: {src}"
                        ),
                        "type": "consistency",
                    }
                )

    errors = _deduplicate_errors(errors)
    if errors:
        return ValidationResult(is_valid=False, errors=errors)
    return ValidationResult(is_valid=True)
