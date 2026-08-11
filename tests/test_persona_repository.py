import uuid

import pytest
from migration_intelligence.models.intelligence import (
    MigrationConfidenceLevel,
    MigrationIntelligence,
)
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.persona import PersonaRepository
from migration_intelligence.schemas.persona import (
    PersonaIntelligenceCreate,
    PersonaIntelligenceUpdate,
)


@pytest.fixture
def tag() -> str:
    return uuid.uuid4().hex


@pytest.mark.asyncio
async def _create_intelligence(db_session) -> MigrationIntelligence:
    project = Project(name="Persona Repo Project")
    db_session.add(project)
    await db_session.commit()
    intelligence = MigrationIntelligence(
        project_id=project.id,
        confidence_level=MigrationConfidenceLevel.HIGH,
    )
    db_session.add(intelligence)
    await db_session.commit()
    return intelligence


@pytest.mark.asyncio
async def test_repository_create(db_session):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    data = PersonaIntelligenceCreate(
        migration_intelligence_id=intelligence.id,
        adapted_summary="summary",
        persona_profile='{"name": "architect"}',
    )
    item = await repo.create(data)

    assert item.id is not None
    assert isinstance(item.id, uuid.UUID)
    assert item.migration_intelligence_id == intelligence.id
    assert item.adapted_summary == "summary"
    assert item.persona_profile == '{"name": "architect"}'


@pytest.mark.asyncio
async def test_repository_get(db_session):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    data = PersonaIntelligenceCreate(
        migration_intelligence_id=intelligence.id,
    )
    created = await repo.create(data)

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.id == created.id


@pytest.mark.asyncio
async def test_repository_get_not_found(db_session):
    repo = PersonaRepository(db_session)
    fetched = await repo.get(uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_update(db_session):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    data = PersonaIntelligenceCreate(
        migration_intelligence_id=intelligence.id,
        adapted_summary="original",
    )
    item = await repo.create(data)

    update = PersonaIntelligenceUpdate(adapted_summary="updated")
    updated = await repo.update(item.id, update)

    assert updated is not None
    assert updated.adapted_summary == "updated"


@pytest.mark.asyncio
async def test_repository_update_not_found(db_session):
    repo = PersonaRepository(db_session)
    update = PersonaIntelligenceUpdate(adapted_summary="NotFound")
    result = await repo.update(uuid.uuid4(), update)
    assert result is None


@pytest.mark.asyncio
async def test_repository_delete(db_session):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    data = PersonaIntelligenceCreate(
        migration_intelligence_id=intelligence.id,
    )
    item = await repo.create(data)

    deleted = await repo.delete(item.id)
    assert deleted is True

    fetched = await repo.get(item.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_delete_not_found(db_session):
    repo = PersonaRepository(db_session)
    result = await repo.delete(uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_repository_search_with_filters(db_session, tag):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            adapted_summary=f"summary_a_{tag}",
        )
    )
    await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            adapted_summary=f"summary_b_{tag}",
        )
    )

    items, total = await repo.search(filters={"adapted_summary": f"summary_a_{tag}"})
    assert total == 1
    assert len(items) == 1


@pytest.mark.asyncio
async def test_repository_search_pagination(db_session, tag):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    for i in range(5):
        await repo.create(
            PersonaIntelligenceCreate(
                migration_intelligence_id=intelligence.id,
                adapted_summary=f"s_{tag}_{i}",
            )
        )

    items, total = await repo.search(
        filters={"adapted_summary": f"s_{tag}_0"},
        offset=0,
        limit=10,
    )
    assert total == 1
    assert len(items) == 1


@pytest.mark.asyncio
async def test_repository_search_filter_and_pagination(db_session, tag):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            persona_profile=f"profile_a_{tag}",
        )
    )
    await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            persona_profile=f"profile_a_{tag}",
        )
    )
    await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            persona_profile=f"profile_b_{tag}",
        )
    )

    items, total = await repo.search(
        filters={"persona_profile": f"profile_a_{tag}"},
        offset=0,
        limit=10,
    )
    assert total == 2
    assert len(items) == 2


@pytest.mark.asyncio
async def test_repository_search_filter_no_match(db_session, tag):
    repo = PersonaRepository(db_session)

    items, total = await repo.search(filters={"adapted_summary": f"no_match_{tag}"})
    assert total == 0
    assert items == []


@pytest.mark.asyncio
async def test_repository_transactional_consistency(db_session):
    repo = PersonaRepository(db_session)
    intelligence = await _create_intelligence(db_session)

    item_a = await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            adapted_summary="A",
        )
    )
    item_b = await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            adapted_summary="B",
        )
    )

    fetched_a = await repo.get(item_a.id)
    fetched_b = await repo.get(item_b.id)
    assert fetched_a is not None
    assert fetched_b is not None
    assert fetched_a.adapted_summary == "A"
    assert fetched_b.adapted_summary == "B"
