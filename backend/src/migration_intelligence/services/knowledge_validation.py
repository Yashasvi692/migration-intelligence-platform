from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.utils.validation import ValidationResult


def _require_confidence_when_validated(item: KnowledgeItem) -> str | None:
    if (
        item.validation_status == ValidationStatus.VALIDATED
        and item.confidence_score is None
    ):
        return "confidence_score is required when validation_status is validated"
    return None


def _require_description_for_publication(item: KnowledgeItem) -> str | None:
    if not item.description:
        return "description is required for publication"
    return None


def _require_description_when_published(item: KnowledgeItem) -> str | None:
    if item.lifecycle_stage == LifecycleStage.PUBLISHED and not item.description:
        return "description is required for published knowledge items"
    return None


def _require_evidence_for_publication(evidence_count: int) -> str | None:
    if evidence_count == 0:
        return "At least one evidence record is required for publication"
    return None


def _require_relationships_for_publication(relationship_count: int) -> str | None:
    if relationship_count == 0:
        return "At least one relationship is required for publication"
    return None


def _require_metadata_for_publication(has_metadata: bool) -> str | None:
    if not has_metadata:
        return "Metadata is required for publication (use set_metadata)"
    return None


def _require_authoring_source_for_publication(
    authoring_source: str | None,
) -> str | None:
    if not authoring_source:
        return "Authoring source (provenance) is required for publication"
    return None


def validate_knowledge_item(
    item: KnowledgeItem,
    *,
    evidence_count: int = 0,
    relationship_count: int = 0,
    has_metadata: bool = False,
    authoring_source: str | None = None,
) -> ValidationResult:
    errors: list[dict] = []

    confidence_err = _require_confidence_when_validated(item)
    if confidence_err:
        errors.append({"field": [], "message": confidence_err, "type": "business_rule"})

    desc_err = _require_description_when_published(item)
    if desc_err:
        errors.append({"field": [], "message": desc_err, "type": "business_rule"})

    if errors:
        return ValidationResult(is_valid=False, errors=errors)

    return ValidationResult(is_valid=True)


def validate_for_publication(
    item: KnowledgeItem,
    *,
    evidence_count: int = 0,
    relationship_count: int = 0,
    has_metadata: bool = False,
    authoring_source: str | None = None,
) -> ValidationResult:
    errors: list[dict] = []

    if item.validation_status != ValidationStatus.VALIDATED:
        errors.append(
            {
                "field": ["validation_status"],
                "message": "Knowledge item must have validation_status 'validated' before publication",
                "type": "business_rule",
            }
        )
        return ValidationResult(is_valid=False, errors=errors)

    confidence_err = _require_confidence_when_validated(item)
    if confidence_err:
        errors.append({"field": [], "message": confidence_err, "type": "business_rule"})

    desc_err = _require_description_for_publication(item)
    if desc_err:
        errors.append({"field": [], "message": desc_err, "type": "business_rule"})

    evidence_err = _require_evidence_for_publication(evidence_count)
    if evidence_err:
        errors.append({"field": [], "message": evidence_err, "type": "business_rule"})

    rel_err = _require_relationships_for_publication(relationship_count)
    if rel_err:
        errors.append({"field": [], "message": rel_err, "type": "business_rule"})

    meta_err = _require_metadata_for_publication(has_metadata)
    if meta_err:
        errors.append({"field": [], "message": meta_err, "type": "business_rule"})

    source_err = _require_authoring_source_for_publication(authoring_source)
    if source_err:
        errors.append({"field": [], "message": source_err, "type": "business_rule"})

    if errors:
        return ValidationResult(is_valid=False, errors=errors)
    return ValidationResult(is_valid=True)
