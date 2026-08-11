import uuid
from datetime import datetime, timezone

import pytest
from migration_intelligence.models.evidence import EvidenceRecord
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
)
from migration_intelligence.models.project import Project


@pytest.mark.asyncio
async def test_evidence_record_create_and_read(db_session):
    record = EvidenceRecord(
        source_type="documentation",
        source_identifier="DOC-001",
        source_title="Spring Boot Migration Guide",
        retrieval_timestamp=datetime.now(timezone.utc),
        validation_status="validated",
        confidence=0.92,
        content_reference="https://example.com/guide",
        provenance_metadata='{"author": "spring-team"}',
    )
    db_session.add(record)
    await db_session.commit()
    await db_session.refresh(record)

    assert record.id is not None
    assert isinstance(record.id, uuid.UUID)
    assert record.source_type == "documentation"
    assert record.source_identifier == "DOC-001"
    assert record.source_title == "Spring Boot Migration Guide"
    assert record.validation_status == "validated"
    assert record.confidence == 0.92
    assert record.content_reference == "https://example.com/guide"
    assert record.provenance_metadata == '{"author": "spring-team"}'
    assert record.created_at is not None
    assert record.updated_at is not None

    fetched = await db_session.get(EvidenceRecord, record.id)
    assert fetched is not None
    assert fetched.source_title == "Spring Boot Migration Guide"


@pytest.mark.asyncio
async def test_evidence_record_defaults(db_session):
    record = EvidenceRecord(
        source_type="release_notes",
        source_identifier="RN-42",
        source_title="Release Notes v2.0",
    )
    db_session.add(record)
    await db_session.commit()
    await db_session.refresh(record)

    assert isinstance(record.id, uuid.UUID)
    assert record.retrieval_timestamp is None
    assert record.validation_status is None
    assert record.confidence is None
    assert record.content_reference is None
    assert record.provenance_metadata is None
    assert record.knowledge_item_id is None
    assert record.project_id is None


@pytest.mark.asyncio
async def test_evidence_record_update(db_session):
    record = EvidenceRecord(
        source_type="documentation",
        source_identifier="DOC-001",
        source_title="Original Title",
    )
    db_session.add(record)
    await db_session.commit()

    record.source_title = "Updated Title"
    record.validation_status = "reviewed"
    record.confidence = 0.88
    await db_session.commit()
    await db_session.refresh(record)

    assert record.source_title == "Updated Title"
    assert record.validation_status == "reviewed"
    assert record.confidence == 0.88


@pytest.mark.asyncio
async def test_evidence_record_delete(db_session):
    record = EvidenceRecord(
        source_type="documentation",
        source_identifier="DOC-003",
        source_title="To Delete",
    )
    db_session.add(record)
    await db_session.commit()

    await db_session.delete(record)
    await db_session.commit()

    fetched = await db_session.get(EvidenceRecord, record.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_evidence_record_with_knowledge_item(db_session):
    item = KnowledgeItem(
        title="Migration Pattern",
        knowledge_category=KnowledgeCategory.MIGRATION,
    )
    db_session.add(item)
    await db_session.commit()

    record = EvidenceRecord(
        source_type="knowledge",
        source_identifier="KI-001",
        source_title="Evidence for Pattern",
        knowledge_item_id=item.id,
    )
    db_session.add(record)
    await db_session.commit()
    await db_session.refresh(record)

    assert record.knowledge_item_id == item.id


@pytest.mark.asyncio
async def test_evidence_record_with_project(db_session):
    project = Project(name="Test Project")
    db_session.add(project)
    await db_session.commit()

    record = EvidenceRecord(
        source_type="project",
        source_identifier="PRJ-001",
        source_title="Project Evidence",
        project_id=project.id,
    )
    db_session.add(record)
    await db_session.commit()
    await db_session.refresh(record)

    assert record.project_id == project.id


@pytest.mark.asyncio
async def test_evidence_record_with_both_relations(db_session):
    project = Project(name="Relation Project")
    db_session.add(project)
    await db_session.commit()

    item = KnowledgeItem(
        title="Related Knowledge",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    db_session.add(item)
    await db_session.commit()

    record = EvidenceRecord(
        source_type="combined",
        source_identifier="ALL-001",
        source_title="Full Evidence",
        knowledge_item_id=item.id,
        project_id=project.id,
    )
    db_session.add(record)
    await db_session.commit()
    await db_session.refresh(record)

    assert record.knowledge_item_id == item.id
    assert record.project_id == project.id


@pytest.mark.asyncio
async def test_evidence_record_set_null_on_delete(db_session):
    item = KnowledgeItem(
        title="To Be Deleted",
        knowledge_category=KnowledgeCategory.BEST_PRACTICE,
    )
    db_session.add(item)
    await db_session.commit()

    record = EvidenceRecord(
        source_type="knowledge",
        source_identifier="KI-002",
        source_title="Referencing Evidence",
        knowledge_item_id=item.id,
    )
    db_session.add(record)
    await db_session.commit()

    assert record.knowledge_item_id == item.id


@pytest.mark.asyncio
async def test_evidence_record_serialization(db_session):
    record = EvidenceRecord(
        source_type="documentation",
        source_identifier="DOC-100",
        source_title="Serialize Test",
        confidence=0.75,
    )
    db_session.add(record)
    await db_session.commit()
    await db_session.refresh(record)

    from migration_intelligence.schemas.evidence import (
        EvidenceRecordResponse,
    )

    schema = EvidenceRecordResponse.model_validate(record)
    data = schema.model_dump()

    assert data["id"] == record.id
    assert data["source_type"] == "documentation"
    assert data["source_identifier"] == "DOC-100"
    assert data["source_title"] == "Serialize Test"
    assert data["confidence"] == 0.75
    assert data["created_at"] == record.created_at
    assert data["updated_at"] == record.updated_at
