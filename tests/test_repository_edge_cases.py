import uuid

import pytest
from migration_intelligence.models.intelligence import MigrationIntelligence
from migration_intelligence.models.knowledge import KnowledgeCategory
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.repositories.evidence import EvidenceRepository
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.repositories.migration import MigrationRepository
from migration_intelligence.repositories.persona import PersonaRepository
from migration_intelligence.repositories.project import ProjectRepository
from migration_intelligence.schemas.context import ContextCreate
from migration_intelligence.schemas.evidence import (
    EvidenceRecordCreate,
)
from migration_intelligence.schemas.intelligence import (
    MigrationIntelligenceCreate,
    MigrationIntelligenceUpdate,
)
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemUpdate,
)
from migration_intelligence.schemas.persona import (
    PersonaIntelligenceCreate,
    PersonaIntelligenceUpdate,
)
from migration_intelligence.schemas.project import ProjectCreate


@pytest.mark.asyncio
async def test_project_cascade_deletes_context(db_session):
    repo = ProjectRepository(db_session)
    project = await repo.create(ProjectCreate(name="Cascade Project"))

    ctx_repo = ContextRepository(db_session)
    ctx = await ctx_repo.create(ContextCreate(project_id=project.id))
    assert ctx is not None

    deleted = await repo.delete(project.id)
    assert deleted is True

    fetched = await ctx_repo.get(ctx.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_project_cascade_deletes_intelligence(db_session):
    repo = ProjectRepository(db_session)
    project = await repo.create(ProjectCreate(name="Cascade Intel"))

    mig_repo = MigrationRepository(db_session)
    pid = project.id
    mig = await mig_repo.create(MigrationIntelligenceCreate(project_id=pid))

    deleted = await repo.delete(pid)
    assert deleted is True

    fetched = await mig_repo.get(mig.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_search_with_named_filter(db_session):
    repo = ProjectRepository(db_session)
    tag = uuid.uuid4().hex
    await repo.create(ProjectCreate(name=f"Named_{tag}"))
    await repo.create(ProjectCreate(name=f"Other_{tag}"))

    projects, total = await repo.search(filters={"name": f"Named_{tag}"})
    assert total == 1
    assert len(projects) == 1
    assert projects[0].name == f"Named_{tag}"


@pytest.mark.asyncio
async def test_search_empty_filters_returns_by_limit(db_session):
    repo = EvidenceRepository(db_session)
    tag = uuid.uuid4().hex
    for i in range(3):
        await repo.create(
            EvidenceRecordCreate(
                source_type=f"ef_{tag}",
                source_identifier=f"ID-{tag}-{i}",
                source_title=f"EF {i}",
            )
        )

    records, total = await repo.search(filters={})
    assert total >= 3


@pytest.mark.asyncio
async def test_update_partial_fields_only(db_session):
    repo = KnowledgeRepository(db_session)
    item = await repo.create(
        KnowledgeItemCreate(
            title="Partial Update",
            knowledge_category=KnowledgeCategory.MIGRATION,
            description="Original description",
        )
    )

    update = KnowledgeItemUpdate(description="Updated description only")
    updated = await repo.update(item.id, update)

    assert updated is not None
    assert updated.title == "Partial Update"
    assert updated.description == "Updated description only"
    assert updated.knowledge_category == KnowledgeCategory.MIGRATION


@pytest.mark.asyncio
async def test_update_clear_field_to_none(db_session):
    repo = PersonaRepository(db_session)
    project = Project(name="Persona Clear")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()

    persona = await repo.create(
        PersonaIntelligenceCreate(
            migration_intelligence_id=intelligence.id,
            adapted_summary="Original summary",
        )
    )

    update = PersonaIntelligenceUpdate(adapted_summary=None)
    updated = await repo.update(persona.id, update)

    assert updated is not None
    assert updated.adapted_summary is None
    assert updated.persona_profile is None


@pytest.mark.asyncio
async def test_search_limit_zero(db_session):
    repo = EvidenceRepository(db_session)
    tag = uuid.uuid4().hex
    for i in range(3):
        await repo.create(
            EvidenceRecordCreate(
                source_type=f"lim_{tag}",
                source_identifier=f"ID-{tag}-{i}",
                source_title=f"Limit {i}",
            )
        )

    records, total = await repo.search(
        filters={"source_type": f"lim_{tag}"},
        limit=0,
    )
    assert records == []


@pytest.mark.asyncio
async def test_search_offset_beyond_results(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="Offset Beyond")
    db_session.add(project)
    await db_session.commit()

    for i in range(3):
        await repo.create(
            ContextCreate(
                project_id=project.id,
                project_view=f"offset_{i}",
            )
        )

    contexts, total = await repo.search(
        filters={"project_id": project.id},
        offset=100,
    )
    assert contexts == []


@pytest.mark.asyncio
async def test_create_multiple_and_retrieve_all(db_session):
    repo = ContextRepository(db_session)
    project = Project(name="Multi Create")
    db_session.add(project)
    await db_session.commit()

    ids = []
    for i in range(5):
        ctx = await repo.create(
            ContextCreate(
                project_id=project.id,
                project_view=f"multi_{i}",
            )
        )
        ids.append(ctx.id)

    for cid in ids:
        fetched = await repo.get(cid)
        assert fetched is not None

    contexts, total = await repo.search(filters={"project_id": project.id})
    assert len(contexts) >= 5


@pytest.mark.asyncio
async def test_update_multiple_fields_simultaneously(db_session):
    repo = MigrationRepository(db_session)
    project = Project(name="Multi Field")
    db_session.add(project)
    await db_session.commit()

    mig = await repo.create(MigrationIntelligenceCreate(project_id=project.id))

    update = MigrationIntelligenceUpdate(
        findings="New findings",
        decision_context="New context",
    )
    updated = await repo.update(mig.id, update)

    assert updated is not None
    assert updated.findings == "New findings"
    assert updated.decision_context == "New context"
