import uuid
from datetime import date

import pytest
import sqlalchemy as sa
from migration_intelligence.models.technology import (
    Technology,
    TechnologyVersion,
)


@pytest.mark.asyncio
async def test_technology_create_and_read(db_session):
    tech = Technology(
        name="Java",
        category="Programming Language",
        vendor="Oracle",
        description="General-purpose programming language",
        lifecycle_status="Active",
    )
    db_session.add(tech)
    await db_session.commit()
    await db_session.refresh(tech)

    assert tech.id is not None
    assert isinstance(tech.id, uuid.UUID)
    assert tech.name == "Java"
    assert tech.category == "Programming Language"
    assert tech.vendor == "Oracle"
    assert tech.description == "General-purpose programming language"
    assert tech.lifecycle_status == "Active"
    assert tech.created_at is not None
    assert tech.updated_at is not None

    fetched = await db_session.get(Technology, tech.id)
    assert fetched is not None
    assert fetched.name == "Java"


@pytest.mark.asyncio
async def test_technology_defaults(db_session):
    tech = Technology(name="Python", category="Programming Language")
    db_session.add(tech)
    await db_session.commit()
    await db_session.refresh(tech)

    assert isinstance(tech.id, uuid.UUID)
    assert tech.vendor is None
    assert tech.description is None
    assert tech.lifecycle_status is None
    assert tech.created_at is not None
    assert tech.updated_at is not None


@pytest.mark.asyncio
async def test_technology_update(db_session):
    tech = Technology(name="Old Name", category="Framework")
    db_session.add(tech)
    await db_session.commit()

    tech.name = "Updated Name"
    tech.lifecycle_status = "Deprecated"
    await db_session.commit()
    await db_session.refresh(tech)

    assert tech.name == "Updated Name"
    assert tech.lifecycle_status == "Deprecated"


@pytest.mark.asyncio
async def test_technology_delete(db_session):
    tech = Technology(name="To Delete", category="Database")
    db_session.add(tech)
    await db_session.commit()

    await db_session.delete(tech)
    await db_session.commit()

    fetched = await db_session.get(Technology, tech.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_technology_version_create_and_read(db_session):
    tech = Technology(name="Spring Boot", category="Framework")
    db_session.add(tech)
    await db_session.commit()

    version = TechnologyVersion(
        technology_id=tech.id,
        version="3.4.0",
        release_date=date(2025, 5, 15),
        end_of_support_date=date(2027, 5, 15),
        lifecycle_state="Active",
        release_notes_reference="https://example.com/release-notes",
    )
    db_session.add(version)
    await db_session.commit()
    await db_session.refresh(version)

    assert version.id is not None
    assert isinstance(version.id, uuid.UUID)
    assert version.technology_id == tech.id
    assert version.version == "3.4.0"
    assert version.release_date == date(2025, 5, 15)
    assert version.end_of_support_date == date(2027, 5, 15)
    assert version.lifecycle_state == "Active"
    assert version.release_notes_reference == "https://example.com/release-notes"
    assert version.created_at is not None
    assert version.updated_at is not None

    fetched = await db_session.get(TechnologyVersion, version.id)
    assert fetched is not None
    assert fetched.version == "3.4.0"


@pytest.mark.asyncio
async def test_technology_version_defaults(db_session):
    tech = Technology(name="Node.js", category="Runtime")
    db_session.add(tech)
    await db_session.commit()

    version = TechnologyVersion(technology_id=tech.id, version="22.0.0")
    db_session.add(version)
    await db_session.commit()
    await db_session.refresh(version)

    assert version.release_date is None
    assert version.end_of_support_date is None
    assert version.lifecycle_state is None
    assert version.release_notes_reference is None


@pytest.mark.asyncio
async def test_technology_version_cascade_delete(db_session):
    tech = Technology(name="PostgreSQL", category="Database")
    db_session.add(tech)
    await db_session.commit()

    version = TechnologyVersion(technology_id=tech.id, version="16.0")
    db_session.add(version)
    await db_session.commit()
    version_id = version.id

    await db_session.delete(tech)
    await db_session.commit()

    fetched = await db_session.get(TechnologyVersion, version_id)
    assert fetched is None


@pytest.mark.asyncio
async def test_technology_relationship(db_session):
    tech = Technology(name="React", category="Library")
    db_session.add(tech)
    await db_session.commit()

    v1 = TechnologyVersion(technology_id=tech.id, version="18.0")
    v2 = TechnologyVersion(technology_id=tech.id, version="19.0")
    db_session.add_all([v1, v2])
    await db_session.commit()

    result = await db_session.execute(
        sa.select(TechnologyVersion).where(TechnologyVersion.technology_id == tech.id)
    )
    versions = result.scalars().all()
    assert len(versions) == 2
    assert all(v.technology_id == tech.id for v in versions)


@pytest.mark.asyncio
async def test_technology_serialization(db_session):
    tech = Technology(
        name="Docker",
        category="Container Platform",
        vendor="Docker Inc.",
    )
    db_session.add(tech)
    await db_session.commit()
    await db_session.refresh(tech)

    from migration_intelligence.schemas.technology import (
        TechnologyResponse,
    )

    schema = TechnologyResponse.model_validate(tech)
    data = schema.model_dump()

    assert data["id"] == tech.id
    assert data["name"] == "Docker"
    assert data["category"] == "Container Platform"
    assert data["created_at"] == tech.created_at
    assert data["updated_at"] == tech.updated_at


@pytest.mark.asyncio
async def test_technology_version_serialization(db_session):
    tech = Technology(name="Kubernetes", category="Orchestration")
    db_session.add(tech)
    await db_session.commit()

    version = TechnologyVersion(
        technology_id=tech.id,
        version="1.30",
        lifecycle_state="Active",
    )
    db_session.add(version)
    await db_session.commit()
    await db_session.refresh(version)

    from migration_intelligence.schemas.technology import (
        TechnologyVersionResponse,
    )

    schema = TechnologyVersionResponse.model_validate(version)
    data = schema.model_dump()

    assert data["id"] == version.id
    assert data["technology_id"] == tech.id
    assert data["version"] == "1.30"
    assert data["lifecycle_state"] == "Active"
