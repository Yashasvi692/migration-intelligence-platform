import uuid

import pytest
import sqlalchemy as sa
from migration_intelligence.models.context import Context
from migration_intelligence.models.project import Project


@pytest.mark.asyncio
async def test_context_create_and_read(db_session):
    project = Project(name="Test Project")
    db_session.add(project)
    await db_session.commit()

    context = Context(
        project_id=project.id,
        project_view='{"migration_objective": "upgrade"}',
        technology_view='{"languages": ["Python"]}',
    )
    db_session.add(context)
    await db_session.commit()
    await db_session.refresh(context)

    assert context.id is not None
    assert isinstance(context.id, uuid.UUID)
    assert context.project_id == project.id
    assert context.project_view == '{"migration_objective": "upgrade"}'
    assert context.technology_view == '{"languages": ["Python"]}'
    assert context.created_at is not None
    assert context.updated_at is not None

    fetched = await db_session.get(Context, context.id)
    assert fetched is not None
    assert fetched.project_id == project.id


@pytest.mark.asyncio
async def test_context_defaults(db_session):
    project = Project(name="Defaults Test")
    db_session.add(project)
    await db_session.commit()

    context = Context(project_id=project.id)
    db_session.add(context)
    await db_session.commit()
    await db_session.refresh(context)

    assert isinstance(context.id, uuid.UUID)
    assert context.project_view is None
    assert context.technology_view is None
    assert context.version_view is None
    assert context.dependency_view is None
    assert context.configuration_view is None
    assert context.infrastructure_view is None
    assert context.architecture_view is None
    assert context.metadata_view is None
    assert context.confidence_view is None
    assert context.traceability_view is None
    assert context.created_at is not None
    assert context.updated_at is not None


@pytest.mark.asyncio
async def test_context_update(db_session):
    project = Project(name="Update Test")
    db_session.add(project)
    await db_session.commit()

    context = Context(project_id=project.id)
    db_session.add(context)
    await db_session.commit()

    context.project_view = '{"updated": true}'
    context.technology_view = '{"frameworks": ["FastAPI"]}'
    await db_session.commit()
    await db_session.refresh(context)

    assert context.project_view == '{"updated": true}'
    assert context.technology_view == '{"frameworks": ["FastAPI"]}'


@pytest.mark.asyncio
async def test_context_delete(db_session):
    project = Project(name="Delete Test")
    db_session.add(project)
    await db_session.commit()

    context = Context(project_id=project.id)
    db_session.add(context)
    await db_session.commit()

    await db_session.delete(context)
    await db_session.commit()

    fetched = await db_session.get(Context, context.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_context_cascade_delete(db_session):
    project = Project(name="Cascade Test")
    db_session.add(project)
    await db_session.commit()

    context = Context(project_id=project.id)
    db_session.add(context)
    await db_session.commit()
    context_id = context.id

    await db_session.delete(project)
    await db_session.commit()

    fetched = await db_session.get(Context, context_id)
    assert fetched is None


@pytest.mark.asyncio
async def test_context_serialization(db_session):
    project = Project(name="Serialize Test")
    db_session.add(project)
    await db_session.commit()

    context = Context(
        project_id=project.id,
        project_view='{"objective": "migrate"}',
    )
    db_session.add(context)
    await db_session.commit()
    await db_session.refresh(context)

    from migration_intelligence.schemas.context import ContextResponse

    schema = ContextResponse.model_validate(context)
    data = schema.model_dump()

    assert data["id"] == context.id
    assert data["project_id"] == project.id
    assert data["project_view"] == '{"objective": "migrate"}'
    assert data["created_at"] == context.created_at
    assert data["updated_at"] == context.updated_at


@pytest.mark.asyncio
async def test_context_project_relationship(db_session):
    project = Project(name="Relationship Test")
    db_session.add(project)
    await db_session.commit()

    context1 = Context(project_id=project.id, project_view='{"v": 1}')
    context2 = Context(project_id=project.id, project_view='{"v": 2}')
    db_session.add_all([context1, context2])
    await db_session.commit()

    result = await db_session.execute(
        sa.select(Context).where(Context.project_id == project.id)
    )
    contexts = result.scalars().all()
    assert len(contexts) == 2
    assert all(c.project_id == project.id for c in contexts)
