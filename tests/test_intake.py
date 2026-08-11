import uuid

import pytest
from migration_intelligence.models.project import Project
from migration_intelligence.schemas.artifact import IntakeCreate
from migration_intelligence.services.intake import (
    intake_artifact,
    validate_artifact_category,
)


@pytest.mark.asyncio
async def test_supported_artifact_accepted(db_session):
    project = Project(name="Intake Test")
    db_session.add(project)
    await db_session.commit()

    data = IntakeCreate(
        project_id=project.id,
        category="source",
        content="print('hello world')",
        source_reference="main.py",
        connector_reference="github",
        artifact_metadata='{"language": "python"}',
    )

    artifact = await intake_artifact(db_session, data)

    assert artifact.id is not None
    assert isinstance(artifact.id, uuid.UUID)
    assert artifact.project_id == project.id
    assert artifact.category.value == "source"
    assert artifact.content == "print('hello world')"
    assert artifact.source_reference == "main.py"
    assert artifact.connector_reference == "github"
    assert artifact.artifact_metadata == '{"language": "python"}'
    assert artifact.status.value == "pending"


@pytest.mark.asyncio
async def test_unsupported_artifact_rejected(db_session):
    project = Project(name="Reject Test")
    db_session.add(project)
    await db_session.commit()

    data = IntakeCreate(
        project_id=project.id,
        category="unsupported_format",
        content="some content",
    )

    with pytest.raises(ValueError, match="Unsupported artifact category"):
        await intake_artifact(db_session, data)


@pytest.mark.asyncio
async def test_intake_metadata_recorded(db_session):
    project = Project(name="Metadata Test")
    db_session.add(project)
    await db_session.commit()

    data = IntakeCreate(
        project_id=project.id,
        category="dependency",
        content='{"deps": []}',
        source_reference="package.json",
        connector_reference="gitlab",
        artifact_metadata='{"repo": "my-project", "branch": "main"}',
    )

    artifact = await intake_artifact(db_session, data)

    assert artifact.created_at is not None
    assert artifact.updated_at is not None
    assert artifact.source_reference == "package.json"
    assert artifact.connector_reference == "gitlab"
    assert artifact.artifact_metadata == '{"repo": "my-project", "branch": "main"}'


@pytest.mark.asyncio
async def test_intake_creates_pending_job(db_session):
    project = Project(name="Job Test")
    db_session.add(project)
    await db_session.commit()

    data = IntakeCreate(
        project_id=project.id,
        category="documentation",
        content="# Architecture Overview",
    )

    artifact = await intake_artifact(db_session, data)

    assert artifact.status.value == "pending"
    assert artifact.id is not None


@pytest.mark.asyncio
async def test_validate_artifact_category_supported():
    categories = [
        "source",
        "configuration",
        "dependency",
        "documentation",
        "infrastructure",
        "user_context",
    ]
    for cat in categories:
        assert validate_artifact_category(cat) is True


@pytest.mark.asyncio
async def test_validate_artifact_category_unsupported():
    assert validate_artifact_category("unsupported_format") is False
    assert validate_artifact_category("") is False
    assert validate_artifact_category("random") is False


@pytest.mark.asyncio
async def test_all_categories_accepted(db_session):
    project = Project(name="All Cats")
    db_session.add(project)
    await db_session.commit()

    categories = [
        "source",
        "configuration",
        "dependency",
        "documentation",
        "infrastructure",
        "user_context",
    ]
    for cat in categories:
        data = IntakeCreate(
            project_id=project.id, category=cat, content=f"content for {cat}"
        )
        artifact = await intake_artifact(db_session, data)
        assert artifact.category.value == cat
        assert artifact.status.value == "pending"


@pytest.mark.asyncio
async def test_intake_multiple_artifacts_same_project(db_session):
    project = Project(name="Multi Intake")
    db_session.add(project)
    await db_session.commit()

    categories = [
        "source",
        "configuration",
        "dependency",
        "documentation",
        "infrastructure",
        "user_context",
    ]
    for i, cat in enumerate(categories):
        data = IntakeCreate(
            project_id=project.id,
            category=cat,
            content=f"artifact_{i}",
        )
        artifact = await intake_artifact(db_session, data)
        assert artifact.id is not None
