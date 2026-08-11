import uuid

import pytest
from migration_intelligence.models.project import Project, ProjectStatus
from sqlalchemy import select


@pytest.mark.asyncio
async def test_project_create_and_read(db_session):
    project = Project(
        name="Test Project",
        objective="Migrate legacy system",
        current_technology="Java 8",
        target_technology="Java 17",
        priority=5,
    )
    db_session.add(project)
    await db_session.commit()
    await db_session.refresh(project)

    assert project.id is not None
    assert project.name == "Test Project"
    assert project.status == ProjectStatus.CREATED
    assert project.created_at is not None
    assert project.updated_at is not None

    fetched = await db_session.get(Project, project.id)
    assert fetched is not None
    assert fetched.name == project.name
    assert fetched.objective == "Migrate legacy system"


@pytest.mark.asyncio
async def test_project_update(db_session):
    project = Project(name="Old Name")
    db_session.add(project)
    await db_session.commit()

    project.name = "Updated Name"
    project.status = ProjectStatus.ACTIVE
    await db_session.commit()
    await db_session.refresh(project)

    assert project.name == "Updated Name"
    assert project.status == ProjectStatus.ACTIVE


@pytest.mark.asyncio
async def test_project_delete(db_session):
    project = Project(name="To Delete")
    db_session.add(project)
    await db_session.commit()

    await db_session.delete(project)
    await db_session.commit()

    fetched = await db_session.get(Project, project.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_project_defaults(db_session):
    project = Project(name="Defaults Test")
    db_session.add(project)
    await db_session.commit()
    await db_session.refresh(project)

    assert project.status == ProjectStatus.CREATED
    assert isinstance(project.id, uuid.UUID)
    assert project.created_at is not None
    assert project.updated_at is not None
    assert project.objective is None
    assert project.priority is None


@pytest.mark.asyncio
async def test_project_status_enum(db_session):
    for status in ProjectStatus:
        project = Project(name=f"Status {status.value}", status=status)
        db_session.add(project)
    await db_session.commit()

    result = await db_session.execute(select(Project))
    projects = result.scalars().all()
    statuses = {p.status for p in projects if "Status" in p.name}
    assert statuses == set(ProjectStatus)


@pytest.mark.asyncio
async def test_project_serialization(db_session):
    project = Project(name="Serialize Test")
    db_session.add(project)
    await db_session.commit()
    await db_session.refresh(project)

    from migration_intelligence.schemas.project import ProjectResponse

    schema = ProjectResponse.model_validate(project)
    data = schema.model_dump()

    assert data["id"] == project.id
    assert data["name"] == "Serialize Test"
    assert data["status"] == ProjectStatus.CREATED
    assert data["created_at"] == project.created_at
