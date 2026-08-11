import json
import uuid
from dataclasses import dataclass, field
from typing import Any

from migration_intelligence.schemas.context import ContextCreate, ContextUpdate
from migration_intelligence.services.confidence import assess_confidence
from migration_intelligence.services.enrichment import enrich_metadata
from migration_intelligence.services.relation import enrich_relationships
from migration_intelligence.services.scoring import score_context
from migration_intelligence.services.validation import (
    validate_context_consistency,
    validate_context_schema,
)
from migration_intelligence.services.versioning import create_snapshot


@dataclass
class WorkflowResult:
    context_id: uuid.UUID
    schema_valid: bool
    consistency_valid: bool
    version_number: int = 1
    confidence: dict[str, Any] = field(default_factory=dict)
    enrichment: dict[str, Any] = field(default_factory=dict)
    scoring: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


async def run_context_workflow(
    data: dict[str, Any],
    *,
    context_repo: Any,
    existing_context_id: uuid.UUID | None = None,
) -> WorkflowResult:
    warnings: list[str] = []

    schema_result = validate_context_schema(data)
    if not schema_result.is_valid:
        return WorkflowResult(
            context_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
            schema_valid=False,
            consistency_valid=False,
            warnings=[
                e.get("message", "Schema validation failed")
                for e in schema_result.errors
            ],
        )

    consistency_result = validate_context_consistency(data)
    if not consistency_result.is_valid:
        warnings.extend(
            e.get("message", "Consistency warning") for e in consistency_result.errors
        )

    confidence_result = assess_confidence(data)
    data["confidence_view"] = json.dumps(
        confidence_result.quality_metrics.get("view_breakdown", {})
    )

    enrichment_result = enrich_metadata(data)
    data["metadata_view"] = enrichment_result.metadata_view

    relation_result = enrich_relationships(data)
    data["dependency_view"] = relation_result.dependency_view

    scoring_result = score_context(data)

    if scoring_result.missing_information:
        warnings.extend(
            m.get("reason", "Unknown missing information")
            for m in scoring_result.missing_information
        )

    if existing_context_id:
        update = ContextUpdate(
            project_view=data.get("project_view"),
            technology_view=data.get("technology_view"),
            version_view=data.get("version_view"),
            dependency_view=data.get("dependency_view"),
            configuration_view=data.get("configuration_view"),
            infrastructure_view=data.get("infrastructure_view"),
            architecture_view=data.get("architecture_view"),
            metadata_view=data.get("metadata_view"),
            confidence_view=data.get("confidence_view"),
            traceability_view=data.get("traceability_view"),
        )
        context = await context_repo.update(existing_context_id, update)
        if context is None:
            return WorkflowResult(
                context_id=existing_context_id,
                schema_valid=True,
                consistency_valid=consistency_result.is_valid,
                warnings=warnings + ["Context not found for update"],
            )
        context_id = context.id
        existing_versions = await context_repo.get_version_history(context_id)
        version_number = (
            (existing_versions[-1].version_number + 1) if existing_versions else 1
        )
        change_summary = "Context updated via workflow"
    else:
        create = ContextCreate(
            project_id=uuid.UUID(data["project_id"])
            if isinstance(data.get("project_id"), str)
            else data["project_id"],
            project_view=data.get("project_view"),
            technology_view=data.get("technology_view"),
            version_view=data.get("version_view"),
            dependency_view=data.get("dependency_view"),
            configuration_view=data.get("configuration_view"),
            infrastructure_view=data.get("infrastructure_view"),
            architecture_view=data.get("architecture_view"),
            metadata_view=data.get("metadata_view"),
            confidence_view=data.get("confidence_view"),
            traceability_view=data.get("traceability_view"),
        )
        context = await context_repo.create(create)
        context_id = context.id
        version_number = 1
        change_summary = "Context created via workflow"

    await create_snapshot(
        context, change_summary, version_number, context_repo=context_repo
    )

    return WorkflowResult(
        context_id=context_id,
        schema_valid=True,
        consistency_valid=consistency_result.is_valid,
        version_number=version_number,
        confidence={
            "overall_confidence": confidence_result.overall_confidence,
            "overall_score": confidence_result.overall_score,
        },
        enrichment={
            "tags": enrichment_result.tags,
            "classifications": enrichment_result.classifications,
        },
        scoring={
            "completeness_score": scoring_result.completeness_score,
            "quality_metrics": scoring_result.quality_metrics,
            "missing_information": scoring_result.missing_information,
        },
        warnings=warnings,
    )
