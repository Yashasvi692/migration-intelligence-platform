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


@pytest.mark.asyncio
async def test_workflow_creates_initial_version_snapshot(db_session):
    project = Project(name="Version Project")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    result = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    assert result.version_number == 1

    history = await get_version_history(result.context_id, context_repo=repo)
    assert len(history) == 1
    assert history[0].version_number == 1


@pytest.mark.asyncio
async def test_workflow_creates_new_version_on_update(db_session):
    project = Project(name="Update Version")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    first = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    data = _valid_data(project.id)
    data["technology_view"] = (
        '[{"technology_name": "Java", "version": "17", "technology_category": "programming_language"}]'
    )
    second = await run_context_workflow(
        data, context_repo=repo, existing_context_id=first.context_id
    )

    assert second.version_number == 2

    history = await get_version_history(first.context_id, context_repo=repo)
    assert len(history) == 2
    assert [h.version_number for h in history] == [1, 2]


@pytest.mark.asyncio
async def test_get_specific_version(db_session):
    project = Project(name="Specific Version")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    first = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    data = _valid_data(project.id)
    data["technology_view"] = (
        '[{"technology_name": "Python", "version": "3.12", "technology_category": "programming_language"}]'
    )
    await run_context_workflow(
        data, context_repo=repo, existing_context_id=first.context_id
    )

    v1 = await get_version(first.context_id, 1, context_repo=repo)
    assert v1 is not None
    assert v1.version_number == 1

    v2 = await get_version(first.context_id, 2, context_repo=repo)
    assert v2 is not None
    assert v2.version_number == 2


@pytest.mark.asyncio
async def test_get_version_not_found(db_session):
    repo = ContextRepository(db_session)
    result = await get_version(uuid.uuid4(), 1, context_repo=repo)
    assert result is None


@pytest.mark.asyncio
async def test_get_version_history_empty(db_session):
    repo = ContextRepository(db_session)
    history = await get_version_history(uuid.uuid4(), context_repo=repo)
    assert history == []


@pytest.mark.asyncio
async def test_multiple_versions_track_view_changes(db_session):
    project = Project(name="Multiple Versions")
    db_session.add(project)
    await db_session.commit()

    repo = ContextRepository(db_session)
    first = await run_context_workflow(_valid_data(project.id), context_repo=repo)

    for i in range(3):
        data = _valid_data(project.id)
        data["technology_view"] = (
            f'[{{"technology_name": "Tech{i}", "version": "1", "technology_category": "lang"}}]'
        )
        await run_context_workflow(
            data, context_repo=repo, existing_context_id=first.context_id
        )

    history = await get_version_history(first.context_id, context_repo=repo)
    assert len(history) == 4
    assert [h.version_number for h in history] == [1, 2, 3, 4]
