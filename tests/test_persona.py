import uuid

import pytest
from migration_intelligence.models.intelligence import (
    MigrationConfidenceLevel,
    MigrationIntelligence,
)
from migration_intelligence.models.persona import PersonaIntelligence
from migration_intelligence.models.project import Project


@pytest.mark.asyncio
async def test_persona_intelligence_create_and_read(db_session):
    project = Project(name="Persona Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(
        project_id=project.id,
        confidence_level=MigrationConfidenceLevel.HIGH,
    )
    db_session.add(intelligence)
    await db_session.commit()

    persona = PersonaIntelligence(
        migration_intelligence_id=intelligence.id,
        persona_profile='{"name": "lead-architect"}',
        adapted_summary="summary",
        prioritized_findings="findings",
        adapted_insights="insights",
        relevant_risks="risks",
        adapted_recommendations="recommendations",
        supporting_rationale="rationale",
        traceability_references="traceability",
        persona_metadata="metadata",
    )
    db_session.add(persona)
    await db_session.commit()
    await db_session.refresh(persona)

    assert persona.id is not None
    assert isinstance(persona.id, uuid.UUID)
    assert persona.migration_intelligence_id == intelligence.id
    assert persona.persona_profile == '{"name": "lead-architect"}'
    assert persona.adapted_summary == "summary"
    assert persona.prioritized_findings == "findings"
    assert persona.adapted_insights == "insights"
    assert persona.relevant_risks == "risks"
    assert persona.adapted_recommendations == "recommendations"
    assert persona.supporting_rationale == "rationale"
    assert persona.traceability_references == "traceability"
    assert persona.persona_metadata == "metadata"
    assert persona.created_at is not None
    assert persona.updated_at is not None

    fetched = await db_session.get(PersonaIntelligence, persona.id)
    assert fetched is not None
    assert fetched.adapted_summary == "summary"


@pytest.mark.asyncio
async def test_persona_intelligence_defaults(db_session):
    project = Project(name="Default Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()

    persona = PersonaIntelligence(
        migration_intelligence_id=intelligence.id,
    )
    db_session.add(persona)
    await db_session.commit()
    await db_session.refresh(persona)

    assert isinstance(persona.id, uuid.UUID)
    assert persona.persona_profile is None
    assert persona.adapted_summary is None
    assert persona.prioritized_findings is None
    assert persona.adapted_insights is None
    assert persona.relevant_risks is None
    assert persona.adapted_recommendations is None
    assert persona.supporting_rationale is None
    assert persona.traceability_references is None
    assert persona.persona_metadata is None


@pytest.mark.asyncio
async def test_persona_intelligence_update(db_session):
    project = Project(name="Update Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()

    persona = PersonaIntelligence(
        migration_intelligence_id=intelligence.id,
        adapted_summary="original",
    )
    db_session.add(persona)
    await db_session.commit()

    persona.adapted_summary = "updated"
    persona.persona_profile = '{"role": "cto"}'
    await db_session.commit()
    await db_session.refresh(persona)

    assert persona.adapted_summary == "updated"
    assert persona.persona_profile == '{"role": "cto"}'


@pytest.mark.asyncio
async def test_persona_intelligence_delete(db_session):
    project = Project(name="Delete Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()

    persona = PersonaIntelligence(
        migration_intelligence_id=intelligence.id,
    )
    db_session.add(persona)
    await db_session.commit()

    await db_session.delete(persona)
    await db_session.commit()

    fetched = await db_session.get(PersonaIntelligence, persona.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_persona_intelligence_with_migration_intelligence_relation(
    db_session,
):
    project = Project(name="Relation Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(
        project_id=project.id,
        recommendations="rec",
    )
    db_session.add(intelligence)
    await db_session.commit()

    persona = PersonaIntelligence(
        migration_intelligence_id=intelligence.id,
        adapted_recommendations="adapted",
    )
    db_session.add(persona)
    await db_session.commit()
    await db_session.refresh(persona)

    assert persona.migration_intelligence_id == intelligence.id


@pytest.mark.asyncio
async def test_persona_intelligence_serialization(db_session):
    project = Project(name="Serialize Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()

    persona = PersonaIntelligence(
        migration_intelligence_id=intelligence.id,
        adapted_summary="serialize-test",
        persona_metadata="meta",
    )
    db_session.add(persona)
    await db_session.commit()
    await db_session.refresh(persona)

    from migration_intelligence.schemas.persona import (
        PersonaIntelligenceResponse,
    )

    schema = PersonaIntelligenceResponse.model_validate(persona)
    data = schema.model_dump()

    assert data["id"] == persona.id
    assert data["migration_intelligence_id"] == intelligence.id
    assert data["adapted_summary"] == "serialize-test"
    assert data["persona_metadata"] == "meta"
    assert data["created_at"] == persona.created_at
    assert data["updated_at"] == persona.updated_at
