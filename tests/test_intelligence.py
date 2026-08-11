import uuid

import pytest
from migration_intelligence.models.intelligence import (
    MigrationConfidenceLevel,
    MigrationIntelligence,
)
from migration_intelligence.models.project import Project


@pytest.mark.asyncio
async def test_intelligence_create_and_read(db_session):
    project = Project(name="Intel Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(
        project_id=project.id,
        decision_context="context",
        findings="findings",
        insights="insights",
        compatibility_analysis="compat",
        risk_assessment="risk",
        alternative_analysis="alternatives",
        recommendations="recommendations",
        confidence_level=MigrationConfidenceLevel.HIGH,
        supporting_evidence="evidence",
        intelligence_metadata="metadata",
    )
    db_session.add(intelligence)
    await db_session.commit()
    await db_session.refresh(intelligence)

    assert intelligence.id is not None
    assert isinstance(intelligence.id, uuid.UUID)
    assert intelligence.project_id == project.id
    assert intelligence.decision_context == "context"
    assert intelligence.findings == "findings"
    assert intelligence.insights == "insights"
    assert intelligence.compatibility_analysis == "compat"
    assert intelligence.risk_assessment == "risk"
    assert intelligence.alternative_analysis == "alternatives"
    assert intelligence.recommendations == "recommendations"
    assert intelligence.confidence_level == MigrationConfidenceLevel.HIGH
    assert intelligence.supporting_evidence == "evidence"
    assert intelligence.intelligence_metadata == "metadata"
    assert intelligence.created_at is not None
    assert intelligence.updated_at is not None

    fetched = await db_session.get(MigrationIntelligence, intelligence.id)
    assert fetched is not None
    assert fetched.findings == "findings"


@pytest.mark.asyncio
async def test_intelligence_defaults(db_session):
    project = Project(name="Default Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()
    await db_session.refresh(intelligence)

    assert isinstance(intelligence.id, uuid.UUID)
    assert intelligence.decision_context is None
    assert intelligence.findings is None
    assert intelligence.insights is None
    assert intelligence.compatibility_analysis is None
    assert intelligence.risk_assessment is None
    assert intelligence.alternative_analysis is None
    assert intelligence.recommendations is None
    assert intelligence.confidence_level is None
    assert intelligence.supporting_evidence is None
    assert intelligence.intelligence_metadata is None


@pytest.mark.asyncio
async def test_intelligence_update(db_session):
    project = Project(name="Update Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(
        project_id=project.id,
        findings="original",
    )
    db_session.add(intelligence)
    await db_session.commit()

    intelligence.findings = "updated"
    intelligence.confidence_level = MigrationConfidenceLevel.VERIFIED
    await db_session.commit()
    await db_session.refresh(intelligence)

    assert intelligence.findings == "updated"
    assert intelligence.confidence_level == MigrationConfidenceLevel.VERIFIED


@pytest.mark.asyncio
async def test_intelligence_delete(db_session):
    project = Project(name="Delete Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()

    await db_session.delete(intelligence)
    await db_session.commit()

    fetched = await db_session.get(MigrationIntelligence, intelligence.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_intelligence_with_project_relation(db_session):
    project = Project(name="Relation Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(
        project_id=project.id,
        recommendations="recommendations",
    )
    db_session.add(intelligence)
    await db_session.commit()
    await db_session.refresh(intelligence)

    assert intelligence.project_id == project.id


@pytest.mark.asyncio
async def test_intelligence_confidence_levels(db_session):
    project = Project(name="Confidence Project")
    db_session.add(project)
    await db_session.commit()

    for level in MigrationConfidenceLevel:
        intelligence = MigrationIntelligence(
            project_id=project.id,
            confidence_level=level,
        )
        db_session.add(intelligence)
        await db_session.commit()
        await db_session.refresh(intelligence)

        assert intelligence.confidence_level == level


@pytest.mark.asyncio
async def test_intelligence_no_confidence(db_session):
    project = Project(name="No Confidence Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(project_id=project.id)
    db_session.add(intelligence)
    await db_session.commit()
    await db_session.refresh(intelligence)

    assert intelligence.confidence_level is None


@pytest.mark.asyncio
async def test_intelligence_serialization(db_session):
    project = Project(name="Serialize Project")
    db_session.add(project)
    await db_session.commit()

    intelligence = MigrationIntelligence(
        project_id=project.id,
        recommendations="rec",
        confidence_level=MigrationConfidenceLevel.MEDIUM,
    )
    db_session.add(intelligence)
    await db_session.commit()
    await db_session.refresh(intelligence)

    from migration_intelligence.schemas.intelligence import (
        MigrationIntelligenceResponse,
    )

    schema = MigrationIntelligenceResponse.model_validate(intelligence)
    data = schema.model_dump()

    assert data["id"] == intelligence.id
    assert data["project_id"] == project.id
    assert data["recommendations"] == "rec"
    assert data["confidence_level"] == MigrationConfidenceLevel.MEDIUM
    assert data["created_at"] == intelligence.created_at
    assert data["updated_at"] == intelligence.updated_at
