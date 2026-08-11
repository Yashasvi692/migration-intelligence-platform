import uuid

import pytest
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.schemas.context import ContextCreate, ContextUpdate


@pytest.fixture
def tag() -> str:
    return uuid.uuid4().hex


@pytest.mark.asyncio
async def test_repository_create(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="Ctx Project")
    db_session.add(project)
    await db_session.commit()

    data = ContextCreate(
        project_id=project.id,
        project_view="view",
    )
    context = await repo.create(data)

    assert context.id is not None
    assert isinstance(context.id, uuid.UUID)
    assert context.project_id == project.id
    assert context.project_view == "view"


@pytest.mark.asyncio
async def test_repository_get(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="Get Project")
    db_session.add(project)
    await db_session.commit()

    data = ContextCreate(project_id=project.id)
    created = await repo.create(data)

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.id == created.id


@pytest.mark.asyncio
async def test_repository_get_not_found(db_session):
    repo = ContextRepository(db_session)
    fetched = await repo.get(uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_update(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="Update Project")
    db_session.add(project)
    await db_session.commit()

    data = ContextCreate(project_id=project.id, technology_view="old")
    context = await repo.create(data)

    update = ContextUpdate(technology_view="new")
    updated = await repo.update(context.id, update)

    assert updated is not None
    assert updated.technology_view == "new"


@pytest.mark.asyncio
async def test_repository_update_not_found(db_session):
    repo = ContextRepository(db_session)
    update = ContextUpdate(technology_view="test")
    result = await repo.update(uuid.uuid4(), update)
    assert result is None


@pytest.mark.asyncio
async def test_repository_delete(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="Delete Project")
    db_session.add(project)
    await db_session.commit()

    data = ContextCreate(project_id=project.id)
    context = await repo.create(data)

    deleted = await repo.delete(context.id)
    assert deleted is True

    fetched = await repo.get(context.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_delete_not_found(db_session):
    repo = ContextRepository(db_session)
    result = await repo.delete(uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_repository_search_with_filters(db_session, tag):
    repo = ContextRepository(db_session)
    project = Project(name="Filter Project")
    db_session.add(project)
    await db_session.commit()

    await repo.create(
        ContextCreate(
            project_id=project.id,
            project_view=f"view_a_{tag}",
        )
    )
    await repo.create(
        ContextCreate(
            project_id=project.id,
            project_view=f"view_b_{tag}",
        )
    )

    projects, total = await repo.search(filters={"project_view": f"view_a_{tag}"})
    assert total == 1
    assert len(projects) == 1


@pytest.mark.asyncio
async def test_repository_search_pagination(db_session, tag):
    repo = ContextRepository(db_session)
    project = Project(name="Paginate Project")
    db_session.add(project)
    await db_session.commit()

    for i in range(5):
        await repo.create(
            ContextCreate(
                project_id=project.id,
                project_view=f"v_{tag}_{i}",
            )
        )

    projects, total = await repo.search(
        filters={"project_view": f"v_{tag}_0"},
        offset=0,
        limit=10,
    )
    assert total == 1
    assert len(projects) == 1


@pytest.mark.asyncio
async def test_repository_search_filter_and_pagination(db_session, tag):
    repo = ContextRepository(db_session)
    project = Project(name="FP Project")
    db_session.add(project)
    await db_session.commit()

    await repo.create(
        ContextCreate(
            project_id=project.id,
            technology_view=f"t1_{tag}",
        )
    )
    await repo.create(
        ContextCreate(
            project_id=project.id,
            technology_view=f"t1_{tag}",
        )
    )
    await repo.create(
        ContextCreate(
            project_id=project.id,
            technology_view=f"t2_{tag}",
        )
    )

    projects, total = await repo.search(
        filters={"technology_view": f"t1_{tag}"},
        offset=0,
        limit=10,
    )
    assert total == 2
    assert len(projects) == 2


@pytest.mark.asyncio
async def test_repository_search_filter_no_match(db_session, tag):
    repo = ContextRepository(db_session)

    projects, total = await repo.search(filters={"project_view": f"no_match_{tag}"})
    assert total == 0
    assert projects == []


@pytest.mark.asyncio
async def test_repository_transactional_consistency(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="TX Context")
    db_session.add(project)
    await db_session.commit()

    ctx_a = await repo.create(ContextCreate(project_id=project.id, project_view="A"))
    ctx_b = await repo.create(ContextCreate(project_id=project.id, project_view="B"))

    fetched_a = await repo.get(ctx_a.id)
    fetched_b = await repo.get(ctx_b.id)
    assert fetched_a is not None
    assert fetched_b is not None
    assert fetched_a.project_view == "A"
    assert fetched_b.project_view == "B"
