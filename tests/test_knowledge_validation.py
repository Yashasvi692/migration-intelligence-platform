import pytest
from migration_intelligence.models.evidence import EvidenceRecord
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    KnowledgeMetadata,
    KnowledgeRelationship,
    LifecycleStage,
    RelationshipType,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.services.knowledge import (
    publish_knowledge_item,
)
from migration_intelligence.services.knowledge_validation import (
    validate_for_publication,
    validate_knowledge_item,
)


@pytest.fixture
async def draft_item(db_session):
    data = KnowledgeItemCreate(
        title="Validation Test Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="A test item for validation",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.fixture
async def validated_item(db_session):
    data = KnowledgeItemCreate(
        title="Validated Test Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="A validated test item",
        confidence_score=0.85,
        lifecycle_stage=LifecycleStage.VALIDATED,
        validation_status=ValidationStatus.VALIDATED,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.fixture
async def with_metadata(db_session, validated_item):
    meta = KnowledgeMetadata(
        knowledge_item_id=validated_item.id,
        tags='["java", "migration"]',
        labels='{"framework": "spring"}',
        authoring_source="Migration Team",
    )
    db_session.add(meta)
    await db_session.commit()
    return validated_item


@pytest.fixture
async def with_evidence(db_session, validated_item):
    evidence = EvidenceRecord(
        source_type="documentation",
        source_identifier="DOC-001",
        source_title="Migration Guide",
        knowledge_item_id=validated_item.id,
    )
    db_session.add(evidence)
    await db_session.commit()
    return validated_item


@pytest.fixture
async def with_relationship(db_session, validated_item):
    target = KnowledgeItem(
        title="Related Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    db_session.add(target)
    await db_session.commit()
    await db_session.refresh(target)
    rel = KnowledgeRelationship(
        source_knowledge_item_id=validated_item.id,
        target_knowledge_item_id=target.id,
        relationship_type=RelationshipType.REFERENCES,
    )
    db_session.add(rel)
    await db_session.commit()
    return validated_item


@pytest.fixture
async def fully_valid_item(db_session, validated_item):
    meta = KnowledgeMetadata(
        knowledge_item_id=validated_item.id,
        tags='["java", "migration"]',
        labels='{"framework": "spring"}',
        authoring_source="Migration Team",
    )
    db_session.add(meta)
    evidence = EvidenceRecord(
        source_type="documentation",
        source_identifier="DOC-001",
        source_title="Migration Guide",
        knowledge_item_id=validated_item.id,
    )
    db_session.add(evidence)
    target = KnowledgeItem(
        title="Related Item",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
    )
    db_session.add(target)
    await db_session.commit()
    await db_session.refresh(target)
    rel = KnowledgeRelationship(
        source_knowledge_item_id=validated_item.id,
        target_knowledge_item_id=target.id,
        relationship_type=RelationshipType.REFERENCES,
    )
    db_session.add(rel)
    await db_session.commit()
    return validated_item


class TestValidateKnowledgeItem:
    def test_valid_item_passes(self, validated_item):
        result = validate_knowledge_item(validated_item)

        assert result.is_valid is True
        assert result.errors == []

    def test_missing_confidence_when_validated(self, draft_item):
        result = validate_knowledge_item(draft_item)

        assert result.is_valid is True

        draft_item.validation_status = ValidationStatus.VALIDATED
        result = validate_knowledge_item(draft_item)

        assert result.is_valid is False
        assert any("confidence_score" in e["message"] for e in result.errors)

    def test_missing_description_when_published(self, validated_item):
        validated_item.lifecycle_stage = LifecycleStage.PUBLISHED
        validated_item.description = None
        result = validate_knowledge_item(validated_item)

        assert result.is_valid is False
        assert any("description" in e["message"].lower() for e in result.errors)

    def test_description_not_required_before_publish(self, validated_item):
        validated_item.description = None
        result = validate_knowledge_item(validated_item)

        assert result.is_valid is True

    def test_all_checks_pass_for_published(self, validated_item):
        validated_item.lifecycle_stage = LifecycleStage.PUBLISHED
        result = validate_knowledge_item(validated_item)

        assert result.is_valid is True


class TestValidateForPublication:
    def test_rejects_non_validated_status(self, draft_item):
        result = validate_for_publication(draft_item)

        assert result.is_valid is False
        assert any("validated" in e["message"].lower() for e in result.errors)

    def test_rejects_missing_evidence(self, validated_item):
        result = validate_for_publication(
            validated_item,
            evidence_count=0,
            relationship_count=1,
            has_metadata=True,
            authoring_source="Team",
        )

        assert result.is_valid is False
        assert any("evidence record" in e["message"].lower() for e in result.errors)

    def test_rejects_missing_relationships(self, validated_item):
        result = validate_for_publication(
            validated_item,
            evidence_count=1,
            relationship_count=0,
            has_metadata=True,
            authoring_source="Team",
        )

        assert result.is_valid is False
        assert any("relationship" in e["message"].lower() for e in result.errors)

    def test_rejects_missing_metadata(self, validated_item):
        result = validate_for_publication(
            validated_item,
            evidence_count=1,
            relationship_count=1,
            has_metadata=False,
            authoring_source="Team",
        )

        assert result.is_valid is False
        assert any("metadata" in e["message"].lower() for e in result.errors)

    def test_rejects_missing_authoring_source(self, validated_item):
        result = validate_for_publication(
            validated_item,
            evidence_count=1,
            relationship_count=1,
            has_metadata=True,
            authoring_source=None,
        )

        assert result.is_valid is False
        assert any("authoring" in e["message"].lower() for e in result.errors)

    def test_rejects_missing_description(self, validated_item):
        validated_item.description = None
        result = validate_for_publication(
            validated_item,
            evidence_count=1,
            relationship_count=1,
            has_metadata=True,
            authoring_source="Team",
        )

        assert result.is_valid is False
        assert any("description" in e["message"].lower() for e in result.errors)

    def test_rejects_all_missing(self, validated_item):
        result = validate_for_publication(
            validated_item,
            evidence_count=0,
            relationship_count=0,
            has_metadata=False,
            authoring_source=None,
        )

        assert result.is_valid is False
        assert len(result.errors) >= 4

    def test_accepts_when_all_requirements_met(self, validated_item):
        result = validate_for_publication(
            validated_item,
            evidence_count=1,
            relationship_count=1,
            has_metadata=True,
            authoring_source="Migration Team",
        )

        assert result.is_valid is True


class TestPublishRejectsInvalidKnowledge:
    async def test_publish_rejects_missing_evidence(
        self, db_session, with_metadata, with_relationship
    ):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)
        result = await publish_knowledge_item(repo, with_metadata.id)

        assert result.success is False
        assert "validation failed" in result.message.lower()

    async def test_publish_rejects_missing_relationships(
        self, db_session, with_metadata
    ):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)
        result = await publish_knowledge_item(repo, with_metadata.id)

        assert result.success is False
        assert "validation failed" in result.message.lower()

    async def test_publish_rejects_missing_metadata(self, db_session, validated_item):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)
        result = await publish_knowledge_item(repo, validated_item.id)

        assert result.success is False
        assert "validation failed" in result.message.lower()

    async def test_publish_accepts_fully_valid_item(self, db_session, fully_valid_item):
        from migration_intelligence.repositories.knowledge import (
            KnowledgeRepository,
        )

        repo = KnowledgeRepository(db_session)
        result = await publish_knowledge_item(repo, fully_valid_item.id)

        assert result.success is True
