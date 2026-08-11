import uuid

import pytest
from migration_intelligence.models.project import ProjectStatus
from migration_intelligence.repositories.project import ProjectRepository
from migration_intelligence.schemas.project import ProjectCreate, ProjectUpdate


@pytest.mark.asyncio
async def test_repository_create(db_session):
    repo = ProjectRepository(db_session)
    data = ProjectCreate(name="Test Project", priority=5)
    project = await repo.create(data)

    assert project.id is not None
    assert isinstance(project.id, uuid.UUID)
    assert project.name == "Test Project"
    assert project.priority == 5
    assert project.status == ProjectStatus.CREATED


@pytest.mark.asyncio
async def test_repository_get(db_session):
    repo = ProjectRepository(db_session)
    data = ProjectCreate(name="Get Test")
    created = await repo.create(data)

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.name == "Get Test"


@pytest.mark.asyncio
async def test_repository_get_not_found(db_session):
    repo = ProjectRepository(db_session)
    fetched = await repo.get(uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_update(db_session):
    repo = ProjectRepository(db_session)
    data = ProjectCreate(name="Original")
    project = await repo.create(data)

    update = ProjectUpdate(name="Updated", priority=10)
    updated = await repo.update(project.id, update)

    assert updated is not None
    assert updated.name == "Updated"
    assert updated.priority == 10


@pytest.mark.asyncio
async def test_repository_update_not_found(db_session):
    repo = ProjectRepository(db_session)
    update = ProjectUpdate(name="NotFound")
    result = await repo.update(uuid.uuid4(), update)
    assert result is None


@pytest.mark.asyncio
async def test_repository_delete(db_session):
    repo = ProjectRepository(db_session)
    data = ProjectCreate(name="Delete Me")
    project = await repo.create(data)

    deleted = await repo.delete(project.id)
    assert deleted is True

    fetched = await repo.get(project.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_delete_not_found(db_session):
    repo = ProjectRepository(db_session)
    result = await repo.delete(uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_repository_search_with_filters(db_session):
    repo = ProjectRepository(db_session)
    tag = uuid.uuid4().hex
    await repo.create(
        ProjectCreate(
            name=f"Active_{tag}",
            current_technology=f"java_{tag}",
        )
    )
    await repo.create(
        ProjectCreate(
            name=f"Archived_{tag}",
            current_technology=f"dotnet_{tag}",
        )
    )

    projects, total = await repo.search(filters={"current_technology": f"java_{tag}"})
    assert total == 1
    assert projects[0].name == f"Active_{tag}"


@pytest.mark.asyncio
async def test_repository_search_pagination(db_session):
    repo = ProjectRepository(db_session)
    tag = uuid.uuid4().hex
    for i in range(5):
        await repo.create(ProjectCreate(name=f"P_{tag}_{i}"))

    projects, total = await repo.search(
        filters={"name": f"P_{tag}_0"},
        offset=0,
        limit=10,
    )
    assert total == 1
    assert len(projects) == 1


@pytest.mark.asyncio
async def test_repository_search_filter_and_pagination(db_session):
    repo = ProjectRepository(db_session)
    tag = uuid.uuid4().hex
    await repo.create(
        ProjectCreate(
            name=f"A1_{tag}",
            current_technology=f"java_{tag}",
        )
    )
    await repo.create(
        ProjectCreate(
            name=f"A2_{tag}",
            current_technology=f"java_{tag}",
        )
    )
    await repo.create(
        ProjectCreate(
            name=f"B1_{tag}",
            current_technology=f"dotnet_{tag}",
        )
    )

    projects, total = await repo.search(
        filters={"current_technology": f"java_{tag}"},
        offset=0,
        limit=10,
    )
    assert total == 2
    assert len(projects) == 2


@pytest.mark.asyncio
async def test_repository_search_filter_no_match(db_session):
    repo = ProjectRepository(db_session)
    tag = uuid.uuid4().hex

    projects, total = await repo.search(
        filters={"current_technology": f"nonexistent_{tag}"}
    )
    assert total == 0
    assert projects == []


@pytest.mark.asyncio
async def test_repository_transactional_consistency(db_session):
    repo = ProjectRepository(db_session)
    project_a = await repo.create(ProjectCreate(name="A"))
    project_b = await repo.create(ProjectCreate(name="B"))

    fetched_a = await repo.get(project_a.id)
    fetched_b = await repo.get(project_b.id)
    assert fetched_a is not None
    assert fetched_b is not None
    assert fetched_a.name == "A"
    assert fetched_b.name == "B"
