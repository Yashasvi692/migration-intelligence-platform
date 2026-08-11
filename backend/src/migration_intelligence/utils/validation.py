import uuid as _uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError


@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_entity(
    schema_cls: type[BaseModel],
    data: dict[str, Any],
) -> ValidationResult:
    try:
        schema_cls(**data)
        return ValidationResult(is_valid=True)
    except ValidationError as e:
        return ValidationResult(
            is_valid=False,
            errors=[
                {
                    "field": list(err.get("loc", [])),
                    "message": err.get("msg", str(err)),
                    "type": err.get("type", "unknown"),
                }
                for err in e.errors()
            ],
        )


BusinessRule = Callable[[dict[str, Any]], str | None]


def validate_business_rules(
    data: dict[str, Any],
    rules: list[BusinessRule],
) -> ValidationResult:
    errors: list[dict[str, Any]] = []
    for rule in rules:
        error = rule(data)
        if error is not None:
            errors.append(
                {
                    "field": [],
                    "message": error,
                    "type": "business_rule",
                }
            )
    if errors:
        return ValidationResult(is_valid=False, errors=errors)
    return ValidationResult(is_valid=True)


def require_reference(field_name: str) -> BusinessRule:
    def rule(data: dict[str, Any]) -> str | None:
        if data.get(field_name) is None:
            return f"'{field_name}' is required"
        return None

    return rule


def require_valid_uuid(field_name: str) -> BusinessRule:
    def rule(data: dict[str, Any]) -> str | None:
        value = data.get(field_name)
        if value is not None:
            try:
                _uuid.UUID(str(value))
            except (ValueError, AttributeError):
                return f"'{field_name}' must be a valid UUID"
        return None

    return rule


def require_at_least_one_reference(fields: list[str]) -> BusinessRule:
    def rule(data: dict[str, Any]) -> str | None:
        if not any(data.get(f) is not None for f in fields):
            return f"At least one reference is required: {', '.join(fields)}"
        return None

    return rule


def validate_relationships(
    data: dict[str, Any],
    relationship_rules: list[BusinessRule],
) -> ValidationResult:
    return validate_business_rules(data, relationship_rules)


def validate_serialization(
    schema_cls: type[BaseModel],
    data: dict[str, Any] | Any,
) -> ValidationResult:
    try:
        if isinstance(data, dict):
            schema_cls(**data)
        else:
            schema_cls.model_validate(data)
        return ValidationResult(is_valid=True)
    except ValidationError as e:
        return ValidationResult(
            is_valid=False,
            errors=[
                {
                    "field": list(err.get("loc", [])),
                    "message": err.get("msg", str(err)),
                    "type": "serialization",
                }
                for err in e.errors()
            ],
        )
