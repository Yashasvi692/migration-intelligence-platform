from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.intelligence import (
    MigrationConfidenceLevel,
    MigrationIntelligence,
)
from migration_intelligence.models.project import Project, ProjectStatus
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.repositories.migration import MigrationRepository
from migration_intelligence.repositories.project import ProjectRepository
from migration_intelligence.schemas.context import ContextCreate, ContextUpdate
from migration_intelligence.schemas.intelligence import MigrationIntelligenceCreate
from migration_intelligence.schemas.migration_engine import MigrationIntelligenceResult
from migration_intelligence.schemas.project import ProjectResponse
from migration_intelligence.schemas.retrieval import RetrievalRequest
from migration_intelligence.services.context_import import import_context
from migration_intelligence.services.lifecycle import ProjectLifecycleService
from migration_intelligence.services.migration_engine import (
    execute_migration_intelligence,
)


@dataclass
class AnalysisResult:
    project: ProjectResponse
    intelligence: MigrationIntelligenceResult
    context_id: uuid.UUID | None = None
    knowledge_items_created: int = 0
    relationships_created: int = 0
    rerun: bool = False


async def _generate_or_update_context(
    session: AsyncSession,
    project: Project,
) -> tuple[uuid.UUID, bool]:
    repo = ContextRepository(session)
    existing_contexts, _ = await repo.search(
        filters={"project_id": project.id}, limit=1
    )
    is_update = bool(existing_contexts)

    technologies: list[dict] = []
    versions: list[dict] = []

    if project.current_technology:
        technologies.append(
            {
                "name": project.current_technology,
                "canonical_name": project.current_technology,
                "category": "technology",
                "description": "Current source technology",
            }
        )
        if project.current_version:
            versions.append(
                {
                    "name": project.current_technology,
                    "version": project.current_version,
                }
            )

    if project.target_technology:
        technologies.append(
            {
                "name": project.target_technology,
                "canonical_name": project.target_technology,
                "category": "technology",
                "description": "Target technology for migration",
            }
        )
        if project.target_version:
            versions.append(
                {
                    "name": project.target_technology,
                    "version": project.target_version,
                }
            )

    if is_update:
        update_data = ContextUpdate(
            project_view=json.dumps(
                {
                    "name": project.name,
                    "objective": project.objective,
                    "status": project.status.value,
                }
            ),
            technology_view=json.dumps(technologies) if technologies else None,
            version_view=json.dumps(versions) if versions else None,
        )
        await repo.update(existing_contexts[0].id, update_data)
        return existing_contexts[0].id, True
    else:
        create_data = ContextCreate(
            project_id=project.id,
            project_view=json.dumps(
                {
                    "name": project.name,
                    "objective": project.objective,
                    "status": project.status.value,
                }
            ),
            technology_view=json.dumps(technologies) if technologies else None,
            version_view=json.dumps(versions) if versions else None,
        )
        context = await repo.create(create_data)
        return context.id, False


async def _remove_existing_intelligence(
    session: AsyncSession,
    project_id: uuid.UUID,
) -> None:
    stmt = select(MigrationIntelligence).where(
        MigrationIntelligence.project_id == project_id
    )
    result = await session.execute(stmt)
    existing = list(result.scalars().all())
    for item in existing:
        await session.delete(item)
    if existing:
        await session.commit()


async def run_analysis(
    session: AsyncSession,
    project_id: uuid.UUID,
) -> AnalysisResult:
    project_repo = ProjectRepository(session)
    project = await project_repo.get(project_id)
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    needs_active_transition = project.status in (ProjectStatus.CREATED,)
    if needs_active_transition:
        lifecycle = ProjectLifecycleService(session)
        project = await lifecycle.transition(project.id, ProjectStatus.ACTIVE)

    context_id, context_updated = await _generate_or_update_context(session, project)

    import_result = await import_context(session, context_id)

    objectives: list[str] = []
    if project.objective:
        objectives.append(project.objective)

    technologies: list[str] = []
    if project.current_technology:
        technologies.append(project.current_technology)
    if project.target_technology:
        technologies.append(project.target_technology)

    query = project.objective or f"Migration analysis for {project.name}"

    retrieval_request = RetrievalRequest(
        query=query,
        project_id=project.id,
        technologies=technologies,
        migration_objectives=objectives,
        max_candidates=50,
    )

    intelligence_result = await execute_migration_intelligence(
        session,
        retrieval_request,
        source_tech=project.current_technology,
        target_tech=project.target_technology,
    )

    await _remove_existing_intelligence(session, project.id)

    migration_repo = MigrationRepository(session)
    create_data = MigrationIntelligenceCreate(
        project_id=project.id,
        decision_context=intelligence_result.retrieval_context.model_dump_json()
        if intelligence_result.retrieval_context
        else None,
        findings=json.dumps([f.model_dump() for f in intelligence_result.findings]),
        insights=json.dumps([i.model_dump() for i in intelligence_result.insights]),
        compatibility_analysis=intelligence_result.compatibility.model_dump_json()
        if intelligence_result.compatibility
        else None,
        risk_assessment=json.dumps(
            [r.model_dump() for r in intelligence_result.risk_assessments]
        ),
        alternative_analysis=json.dumps(
            [a.model_dump() for a in intelligence_result.alternatives]
        ),
        recommendations=json.dumps(
            [r.model_dump() for r in intelligence_result.recommendations]
        ),
        confidence_level=MigrationConfidenceLevel(
            intelligence_result.confidence_breakdown.overall
        )
        if intelligence_result.confidence_breakdown
        else None,
        supporting_evidence=intelligence_result.evidence_package.model_dump_json()
        if intelligence_result.evidence_package
        else None,
        intelligence_metadata=json.dumps(intelligence_result.intelligence_metadata),
    )
    await migration_repo.create(create_data)

    lifecycle = ProjectLifecycleService(session)
    await lifecycle.transition(project.id, ProjectStatus.ANALYZED)

    project_resp = ProjectResponse.model_validate(await project_repo.get(project_id))

    created_count = (
        len(import_result.knowledge_items_created)
        if isinstance(import_result.knowledge_items_created, list)
        else 0
    )
    rels_created = (
        len(import_result.relationships_created)
        if isinstance(import_result.relationships_created, list)
        else 0
    )

    return AnalysisResult(
        project=project_resp,
        intelligence=intelligence_result,
        context_id=context_id,
        knowledge_items_created=created_count,
        relationships_created=rels_created,
        rerun=context_updated,
    )
