import uuid

import pytest
from migration_intelligence.models.intelligence import (
    MigrationConfidenceLevel,
)
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.migration import MigrationRepository
from migration_intelligence.schemas.intelligence import (
    MigrationIntelligenceCreate,
    MigrationIntelligenceUpdate,
)


@pytest.fixture
def tag() -> str:
    return uuid.uuid4().hex


@pytest.mark.asyncio
async def _create_project(db_session) -> Project:
    project = Project(name="Migration Repo Project")
    db_session.add(project)
    await db_session.commit()
    return project


@pytest.mark.asyncio
async def test_repository_create(db_session):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    data = MigrationIntelligenceCreate(
        project_id=project.id,
        findings="test findings",
        confidence_level=MigrationConfidenceLevel.HIGH,
    )
    item = await repo.create(data)

    assert item.id is not None
    assert isinstance(item.id, uuid.UUID)
    assert item.project_id == project.id
    assert item.findings == "test findings"
    assert item.confidence_level == MigrationConfidenceLevel.HIGH


@pytest.mark.asyncio
async def test_repository_get(db_session):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    data = MigrationIntelligenceCreate(project_id=project.id)
    created = await repo.create(data)

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.id == created.id


@pytest.mark.asyncio
async def test_repository_get_not_found(db_session):
    repo = MigrationRepository(db_session)
    fetched = await repo.get(uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_update(db_session):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    data = MigrationIntelligenceCreate(
        project_id=project.id,
        findings="original",
    )
    item = await repo.create(data)

    update = MigrationIntelligenceUpdate(
        findings="updated",
        confidence_level=MigrationConfidenceLevel.VERIFIED,
    )
    updated = await repo.update(item.id, update)

    assert updated is not None
    assert updated.findings == "updated"
    assert updated.confidence_level == MigrationConfidenceLevel.VERIFIED


@pytest.mark.asyncio
async def test_repository_update_not_found(db_session):
    repo = MigrationRepository(db_session)
    update = MigrationIntelligenceUpdate(findings="NotFound")
    result = await repo.update(uuid.uuid4(), update)
    assert result is None


@pytest.mark.asyncio
async def test_repository_delete(db_session):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    data = MigrationIntelligenceCreate(project_id=project.id)
    item = await repo.create(data)

    deleted = await repo.delete(item.id)
    assert deleted is True

    fetched = await repo.get(item.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_delete_not_found(db_session):
    repo = MigrationRepository(db_session)
    result = await repo.delete(uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_repository_search_with_filters(db_session, tag):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    await repo.create(
        MigrationIntelligenceCreate(
            project_id=project.id,
            findings=f"findings_a_{tag}",
        )
    )
    await repo.create(
        MigrationIntelligenceCreate(
            project_id=project.id,
            findings=f"findings_b_{tag}",
        )
    )

    items, total = await repo.search(filters={"findings": f"findings_a_{tag}"})
    assert total == 1
    assert len(items) == 1


@pytest.mark.asyncio
async def test_repository_search_pagination(db_session, tag):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    for i in range(5):
        await repo.create(
            MigrationIntelligenceCreate(
                project_id=project.id,
                findings=f"f_{tag}_{i}",
            )
        )

    items, total = await repo.search(
        filters={"findings": f"f_{tag}_0"},
        offset=0,
        limit=10,
    )
    assert total == 1
    assert len(items) == 1


@pytest.mark.asyncio
async def test_repository_search_filter_and_pagination(db_session, tag):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    await repo.create(
        MigrationIntelligenceCreate(
            project_id=project.id,
            recommendations=f"rec_a_{tag}",
        )
    )
    await repo.create(
        MigrationIntelligenceCreate(
            project_id=project.id,
            recommendations=f"rec_a_{tag}",
        )
    )
    await repo.create(
        MigrationIntelligenceCreate(
            project_id=project.id,
            recommendations=f"rec_b_{tag}",
        )
    )

    items, total = await repo.search(
        filters={"recommendations": f"rec_a_{tag}"},
        offset=0,
        limit=10,
    )
    assert total == 2
    assert len(items) == 2


@pytest.mark.asyncio
async def test_repository_search_filter_no_match(db_session, tag):
    repo = MigrationRepository(db_session)

    items, total = await repo.search(filters={"findings": f"no_match_{tag}"})
    assert total == 0
    assert items == []


@pytest.mark.asyncio
async def test_repository_transactional_consistency(db_session):
    repo = MigrationRepository(db_session)
    project = await _create_project(db_session)

    mig_a = await repo.create(
        MigrationIntelligenceCreate(project_id=project.id, findings="A")
    )
    mig_b = await repo.create(
        MigrationIntelligenceCreate(project_id=project.id, findings="B")
    )

    fetched_a = await repo.get(mig_a.id)
    fetched_b = await repo.get(mig_b.id)
    assert fetched_a is not None
    assert fetched_b is not None
    assert fetched_a.findings == "A"
    assert fetched_b.findings == "B"
