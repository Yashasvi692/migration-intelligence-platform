import uuid

import pytest
from migration_intelligence.core.database import async_session_factory
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.project import ProjectRepository
from migration_intelligence.schemas.project import ProjectCreate


@pytest.mark.asyncio
async def test_transaction_rollback_discards_new_object(db_session):
    repo = ProjectRepository(db_session)
    project = Project(id=uuid.uuid4(), name=f"rollback_new_{uuid.uuid4().hex}")
    db_session.add(project)
    await db_session.rollback()

    fetched = await repo.get(project.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_transaction_rollback_restores_deleted_object(db_session):
    repo = ProjectRepository(db_session)
    created = await repo.create(ProjectCreate(name=f"rollback_del_{uuid.uuid4().hex}"))
    project_id = created.id

    await db_session.delete(created)
    await db_session.flush()

    invisible = await repo.get(project_id)
    assert invisible is None

    await db_session.rollback()

    restored = await repo.get(project_id)
    assert restored is not None
    assert restored.name == created.name


@pytest.mark.asyncio
async def test_transaction_isolation_between_sessions():
    project_id = uuid.uuid4()
    name = f"isolation_{uuid.uuid4().hex}"

    async with async_session_factory() as session_a:
        project = Project(id=project_id, name=name)
        session_a.add(project)
        await session_a.flush()

        visible = await session_a.get(Project, project_id)
        assert visible is not None

        async with async_session_factory() as session_b:
            invisible = await session_b.get(Project, project_id)
            assert invisible is None

        await session_a.commit()

    async with async_session_factory() as session_c:
        persisted = await session_c.get(Project, project_id)
        assert persisted is not None
        assert persisted.name == name


@pytest.mark.asyncio
async def test_transaction_atomic_multiple_creates(db_session):
    repo = ProjectRepository(db_session)
    name_a = f"atomic_a_{uuid.uuid4().hex}"
    name_b = f"atomic_b_{uuid.uuid4().hex}"

    project_a = await repo.create(ProjectCreate(name=name_a))
    project_b = await repo.create(ProjectCreate(name=name_b))

    assert project_a.id is not None
    assert project_b.id is not None

    fetched_a = await repo.get(project_a.id)
    fetched_b = await repo.get(project_b.id)
    assert fetched_a is not None
    assert fetched_b is not None
    assert fetched_a.name == name_a
    assert fetched_b.name == name_b


@pytest.mark.asyncio
async def test_transaction_session_recovers_after_rollback(db_session):
    repo = ProjectRepository(db_session)

    project = Project(id=uuid.uuid4(), name=f"recover_{uuid.uuid4().hex}")
    db_session.add(project)
    await db_session.rollback()

    recovered = await repo.create(ProjectCreate(name=f"recovered_{uuid.uuid4().hex}"))
    assert recovered.id is not None
    fetched = await repo.get(recovered.id)
    assert fetched is not None
