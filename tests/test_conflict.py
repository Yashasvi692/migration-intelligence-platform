import json
import uuid
from unittest.mock import patch

import pytest
import pytest_asyncio
from migration_intelligence.models.context import Context
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeItem,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.models.project import Project
from migration_intelligence.schemas.conflict import ConflictType, ResolutionPolicy
from migration_intelligence.services.conflict import (
    detect_conflicts,
    resolve_conflicts,
)
from sqlalchemy import text


@pytest_asyncio.fixture(autouse=True)
async def clean_db(db_session):
    for table in (
        "knowledge_embedding",
        "knowledge_search_index",
        "knowledge_relationship",
        "knowledge_metadata",
        "knowledge_item",
        "context_version",
        "context",
        "project",
    ):
        await db_session.execute(text(f"DELETE FROM {table}"))
    await db_session.commit()


@pytest.fixture(autouse=True)
def _mock_indexes():
    with (
        patch("migration_intelligence.services.knowledge.semantic_index"),
        patch("migration_intelligence.services.knowledge.search_index"),
    ):
        yield


@pytest_asyncio.fixture
async def project(db_session):
    p = Project(name="Conflict Test")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    return p


def _view(*names_or_dicts):
    items = []
    for item in names_or_dicts:
        if isinstance(item, str):
            items.append({"canonical_name": item, "category": "programming_language"})
        else:
            items.append(item)
    return json.dumps(items)


@pytest_asyncio.fixture
async def existing_item(db_session):
    item = KnowledgeItem(
        title="Python",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


async def test_detect_no_conflicts(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("BrandNewTech"),
    )
    db_session.add(ctx)
    await db_session.commit()

    conflicts = await detect_conflicts(db_session, ctx.id)
    assert conflicts == []


async def test_detect_duplicate_title(db_session, project, existing_item):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Python"),
    )
    db_session.add(ctx)
    await db_session.commit()

    conflicts = await detect_conflicts(db_session, ctx.id)
    assert len(conflicts) == 1
    assert conflicts[0].source_title == "Python"
    assert conflicts[0].existing_item_id == existing_item.id


async def test_detect_category_mismatch(db_session, project, existing_item):
    entity = {"canonical_name": "Python", "category": "migration"}
    ctx = Context(
        project_id=project.id,
        technology_view=json.dumps([entity]),
    )
    db_session.add(ctx)
    await db_session.commit()

    conflicts = await detect_conflicts(db_session, ctx.id)
    type_ids = {c.conflict_type for c in conflicts}
    assert ConflictType.CATEGORY_MISMATCH in type_ids


async def test_detect_description_conflict(db_session, project):
    item = KnowledgeItem(
        title="Python",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Original description",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    entity = {
        "canonical_name": "Python",
        "category": "technology",
        "description": "A different description",
    }
    ctx = Context(
        project_id=project.id,
        technology_view=json.dumps([entity]),
    )
    db_session.add(ctx)
    await db_session.commit()

    conflicts = await detect_conflicts(db_session, ctx.id)
    type_ids = {c.conflict_type for c in conflicts}
    assert ConflictType.DESCRIPTION_CONFLICT in type_ids


async def test_resolve_skip_keeps_existing(db_session, project, existing_item):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Python"),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await resolve_conflicts(db_session, ctx.id, ResolutionPolicy.SKIP)
    assert result.skipped == 1
    assert result.resolved == 0


async def test_resolve_overwrite_updates_category(db_session, project):
    item = KnowledgeItem(
        title="Python",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    entity = {"canonical_name": "Python", "category": "migration"}
    ctx = Context(
        project_id=project.id,
        technology_view=json.dumps([entity]),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await resolve_conflicts(db_session, ctx.id, ResolutionPolicy.OVERWRITE)
    assert result.resolved >= 1

    updated = await db_session.get(KnowledgeItem, item.id)
    assert updated.knowledge_category == KnowledgeCategory.MIGRATION


async def test_detect_no_conflicts_for_new_items(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("UniqueNewTech"),
    )
    db_session.add(ctx)
    await db_session.commit()

    conflicts = await detect_conflicts(db_session, ctx.id)
    assert conflicts == []


async def test_detect_multiple_conflicts(db_session, project, existing_item):
    item2 = KnowledgeItem(
        title="Django",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    db_session.add(item2)
    await db_session.commit()
    await db_session.refresh(item2)

    ctx = Context(
        project_id=project.id,
        technology_view=_view("Python", "Django"),
    )
    db_session.add(ctx)
    await db_session.commit()

    conflicts = await detect_conflicts(db_session, ctx.id)
    assert len(conflicts) >= 2


async def test_resolve_keep_existing(db_session, project, existing_item):
    entity = {"canonical_name": "Python", "category": "migration"}
    ctx = Context(
        project_id=project.id,
        technology_view=json.dumps([entity]),
    )
    db_session.add(ctx)
    await db_session.commit()

    original_cat = existing_item.knowledge_category

    result = await resolve_conflicts(db_session, ctx.id, ResolutionPolicy.KEEP_EXISTING)
    assert result.resolved == 1

    updated = await db_session.get(KnowledgeItem, existing_item.id)
    assert updated.knowledge_category == original_cat


async def test_detect_context_not_found(db_session):
    conflicts = await detect_conflicts(
        db_session, uuid.UUID("00000000-0000-0000-0000-000000000000")
    )
    assert conflicts == []
