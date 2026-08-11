import json
from unittest.mock import patch

import pytest
import pytest_asyncio
from migration_intelligence.models.context import Context, ContextVersion
from migration_intelligence.models.project import Project
from migration_intelligence.schemas.conflict import ResolutionPolicy
from migration_intelligence.services import search_index, semantic_index
from migration_intelligence.services.conflict import detect_conflicts, resolve_conflicts
from migration_intelligence.services.context_import import import_context
from migration_intelligence.services.context_sync import incremental_sync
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
        patch.object(search_index, "incremental_update"),
        patch.object(semantic_index, "incremental_update"),
    ):
        yield


@pytest_asyncio.fixture
async def project(db_session):
    p = Project(name="E2E Pipeline Test")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    return p


async def test_full_pipeline_import_sync(db_session, project):
    tech_view = json.dumps(
        [
            {"canonical_name": "Python", "category": "programming_language"},
            {"canonical_name": "Django", "category": "framework"},
            {"canonical_name": "PostgreSQL", "category": "database"},
        ]
    )
    dep_view = json.dumps(
        [
            {
                "source_entity": "Django",
                "target_entity": "Python",
                "dependency_type": "depends_on",
            },
        ]
    )
    ctx = Context(
        project_id=project.id,
        technology_view=tech_view,
        dependency_view=dep_view,
    )
    db_session.add(ctx)
    await db_session.commit()

    i_result = await import_context(db_session, ctx.id)
    assert i_result.success
    assert len(i_result.knowledge_items_created) == 3
    assert len(i_result.relationships_created) == 1

    items = (
        await db_session.execute(
            text("SELECT title FROM knowledge_item ORDER BY title")
        )
    ).all()
    titles = {r[0] for r in items}
    assert titles == {"Python", "Django", "PostgreSQL"}

    rels = (
        await db_session.execute(
            text(
                "SELECT source_knowledge_item_id, target_knowledge_item_id FROM knowledge_relationship"
            )
        )
    ).all()
    assert len(rels) == 1

    conflicts = await detect_conflicts(db_session, ctx.id)
    assert len(conflicts) >= 1

    c_result = await resolve_conflicts(
        db_session, ctx.id, ResolutionPolicy.KEEP_EXISTING
    )
    assert c_result.resolved >= 1


async def test_incremental_sync_pipeline(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=json.dumps(
            [
                {"canonical_name": "Go", "category": "programming_language"},
            ]
        ),
    )
    db_session.add(ctx)

    cv1 = ContextVersion(
        context=ctx,
        version_number=1,
        technology_view=json.dumps(
            [
                {"canonical_name": "Go", "category": "programming_language"},
            ]
        ),
    )
    db_session.add(cv1)
    await db_session.commit()

    r1 = await incremental_sync(db_session, ctx.id)
    assert r1.success
    assert r1.knowledge_items_created == 1

    ctx.technology_view = json.dumps(
        [
            {"canonical_name": "Go", "category": "programming_language"},
            {"canonical_name": "Kubernetes", "category": "orchestration"},
        ]
    )
    cv2 = ContextVersion(
        context=ctx,
        version_number=2,
        technology_view=json.dumps(
            [
                {"canonical_name": "Go", "category": "programming_language"},
                {"canonical_name": "Kubernetes", "category": "orchestration"},
            ]
        ),
    )
    db_session.add(cv2)
    await db_session.commit()

    r2 = await incremental_sync(db_session, ctx.id, previous_version_number=1)
    assert r2.success
    assert r2.knowledge_items_created == 1
    assert r2.changes[0].entity_name == "Kubernetes"

    items = (
        await db_session.execute(
            text("SELECT title FROM knowledge_item ORDER BY title")
        )
    ).all()
    titles = {r[0] for r in items}
    assert titles == {"Go", "Kubernetes"}


async def test_import_then_search(db_session, project):
    tech_view = json.dumps(
        [
            {"canonical_name": "FastAPI", "category": "framework"},
        ]
    )
    ctx = Context(
        project_id=project.id,
        technology_view=tech_view,
    )
    db_session.add(ctx)
    await db_session.commit()

    i_result = await import_context(db_session, ctx.id)
    assert i_result.success, f"import failed: {i_result.errors}"
    assert len(i_result.knowledge_items_created) == 1

    item_id = i_result.knowledge_items_created[0].knowledge_item_id

    from migration_intelligence.models.knowledge import KnowledgeItem

    item = await db_session.get(KnowledgeItem, item_id)
    assert item is not None, f"Item {item_id} not found in DB"
    assert item.title == "FastAPI"


async def test_pipeline_without_relationships(db_session, project):
    tech_view = json.dumps(
        [
            {"canonical_name": "Redis", "category": "cache"},
        ]
    )
    ctx = Context(
        project_id=project.id,
        technology_view=tech_view,
    )
    db_session.add(ctx)
    await db_session.commit()

    i_result = await import_context(db_session, ctx.id)
    assert i_result.success
    assert len(i_result.knowledge_items_created) == 1
    assert i_result.relationships_created == []
