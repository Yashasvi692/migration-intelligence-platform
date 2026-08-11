import uuid

import pytest
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.services.workflow import run_context_workflow


def _valid_data(project_id: uuid.UUID) -> dict:
    return {
        "project_id": str(project_id),
        "technology_view": '[{"technology_name": "Java", "version": "11", "technology_category": "programming_language"}]',
        "version_view": '[{"technology_name": "Java", "version": "11"}]',
        "dependency_view": '[{"source_component": "Java", "target_component": "Spring", "confidence": "high"}]',
        "configuration_view": '[{"key": "port", "value": "8080"}]',
        "infrastructure_view": "[]",
        "architecture_view": "[]",
    }


@pytest.mark.asyncio
async def test_workflow_stores_context_successfully(db_session):
    project = Project(name="Workflow Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    result = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    assert result.schema_valid is True
    assert result.context_id is not None
    assert result.context_id != uuid.UUID("00000000-0000-0000-0000-000000000000")

    stored = await repo.get(result.context_id)
    assert stored is not None
    assert stored.project_id == project.id


@pytest.mark.asyncio
async def test_workflow_preserves_relationships(db_session):
    project = Project(name="Relationships Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    result = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    stored = await repo.get(result.context_id)
    assert stored is not None
    assert stored.dependency_view is not None
    assert "source_component" in stored.dependency_view
    assert "target_component" in stored.dependency_view


@pytest.mark.asyncio
async def test_workflow_enriches_all_views(db_session):
    project = Project(name="Enrich Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    result = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    stored = await repo.get(result.context_id)
    assert stored is not None
    assert stored.metadata_view is not None
    assert stored.confidence_view is not None


@pytest.mark.asyncio
async def test_workflow_returns_scoring_info(db_session):
    project = Project(name="Score Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    result = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    assert "completeness_score" in result.scoring
    assert "quality_metrics" in result.scoring
    assert "missing_information" in result.scoring


@pytest.mark.asyncio
async def test_workflow_rejects_invalid_schema(db_session):
    repo = ContextRepository(db_session)
    data = {"technology_view": "not-json"}

    result = await run_context_workflow(data, context_repo=repo)

    assert result.schema_valid is False
    assert len(result.warnings) > 0


@pytest.mark.asyncio
async def test_workflow_returns_warnings_for_missing_info(db_session):
    project = Project(name="Warn Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    data = {
        "project_id": str(project.id),
        "technology_view": '[{"technology_name": "Java"}]',
    }
    result = await run_context_workflow(data, context_repo=repo)

    assert len(result.warnings) > 0


@pytest.mark.asyncio
async def test_workflow_updates_existing_context(db_session):
    project = Project(name="Update Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    first = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    data = _valid_data(project.id)
    data["technology_view"] = (
        '[{"technology_name": "Python", "version": "3.12", "technology_category": "programming_language"}]'
    )
    second = await run_context_workflow(
        data, context_repo=repo, existing_context_id=first.context_id
    )

    assert second.context_id == first.context_id
    stored = await repo.get(second.context_id)
    assert stored is not None
    assert "Python" in (stored.technology_view or "")


@pytest.mark.asyncio
async def test_workflow_preserves_relationships_in_round_trip(db_session):
    project = Project(name="RoundTrip Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    data = _valid_data(project.id)
    result = await run_context_workflow(data, context_repo=repo)

    stored = await repo.get(result.context_id)
    assert stored is not None
    assert stored.dependency_view is not None

    data2 = {
        "project_id": str(project.id),
        "dependency_view": stored.dependency_view,
    }
    update_result = await run_context_workflow(
        data2, context_repo=repo, existing_context_id=result.context_id
    )
    stored2 = await repo.get(update_result.context_id)
    assert stored2 is not None
    assert stored2.dependency_view is not None
    assert "source_component" in stored2.dependency_view
