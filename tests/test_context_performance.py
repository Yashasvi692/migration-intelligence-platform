import uuid

import pytest
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.services.versioning import (
    get_version,
    get_version_history,
)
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


def _valid_data_no_deps(project_id: uuid.UUID) -> dict:
    return {
        "project_id": str(project_id),
        "technology_view": "[]",
        "version_view": "[]",
        "dependency_view": "[]",
        "configuration_view": "[]",
        "infrastructure_view": "[]",
        "architecture_view": "[]",
    }


@pytest.mark.asyncio
async def test_bulk_context_workflow(db_session):
    repo = ContextRepository(db_session)
    count = 10
    ids = []
    for i in range(count):
        project = Project(name=f"Bulk Workflow {i}")
        db_session.add(project)
        await db_session.commit()

        result = await run_context_workflow(_valid_data(project.id), context_repo=repo)
        assert result.schema_valid is True
        assert result.context_id is not None
        ids.append(result.context_id)

    assert len(ids) == count
    for cid in ids:
        stored = await repo.get(cid)
        assert stored is not None


@pytest.mark.asyncio
async def test_bulk_context_version_history(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="Bulk Versioning")
    db_session.add(project)
    await db_session.commit()

    first = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    versions = 5
    for i in range(versions - 1):
        data = _valid_data(project.id)
        data["configuration_view"] = f'[{{"key": "version", "value": "{i}"}}]'
        await run_context_workflow(
            data, context_repo=repo, existing_context_id=first.context_id
        )

    history = await get_version_history(first.context_id, context_repo=repo)
    assert len(history) == versions

    for v in history:
        fetched = await get_version(
            first.context_id, v.version_number, context_repo=repo
        )
        assert fetched is not None
        assert fetched.version_number == v.version_number


@pytest.mark.asyncio
async def test_bulk_context_scoring(db_session):
    repo = ContextRepository(db_session)
    count = 10
    for i in range(count):
        project = Project(name=f"Bulk Scoring {i}")
        db_session.add(project)
        await db_session.commit()

        result = await run_context_workflow(_valid_data(project.id), context_repo=repo)
        assert result.scoring.get("completeness_score", 0) > 0
