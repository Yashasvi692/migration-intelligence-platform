import json
import uuid
from unittest.mock import patch

import pytest
import pytest_asyncio
from migration_intelligence.models.context import Context, ContextVersion
from migration_intelligence.models.project import Project
from migration_intelligence.services import search_index, semantic_index
from migration_intelligence.services.context_sync import incremental_sync
from sqlalchemy import text


@pytest.fixture(autouse=True)
def _mock_indexes():
    with (
        patch.object(search_index, "incremental_update") as mock_search,
        patch.object(semantic_index, "incremental_update") as mock_semantic,
    ):
        yield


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


@pytest_asyncio.fixture
async def project(db_session):
    p = Project(name="Sync Test Project")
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


def _dep_view(*pairs):
    items = []
    for src, tgt, dep_type in pairs:
        items.append(
            {"source_entity": src, "target_entity": tgt, "dependency_type": dep_type}
        )
    return json.dumps(items)


@pytest.mark.asyncio
async def test_sync_with_no_previous_version_imports_all(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Python", "Django"),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await incremental_sync(db_session, ctx.id)
    assert result.success
    assert result.knowledge_items_created == 2
    assert len(result.changes) == 2


@pytest.mark.asyncio
async def test_sync_skips_when_no_new_version(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Python"),
    )
    db_session.add(ctx)

    cv = ContextVersion(
        context=ctx,
        version_number=1,
        technology_view=_view("Python"),
    )
    db_session.add(cv)
    await db_session.commit()

    result = await incremental_sync(db_session, ctx.id, previous_version_number=1)
    assert result.success
    assert result.knowledge_items_created == 0
    assert result.changes == []


@pytest.mark.asyncio
async def test_sync_detects_new_technologies(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Python"),
    )
    db_session.add(ctx)

    cv1 = ContextVersion(
        context=ctx,
        version_number=1,
        technology_view=_view("Python"),
    )
    db_session.add(cv1)

    ctx.technology_view = _view("Python", "Django", "PostgreSQL")
    cv2 = ContextVersion(
        context=ctx,
        version_number=2,
        technology_view=_view("Python", "Django", "PostgreSQL"),
    )
    db_session.add(cv2)
    await db_session.commit()

    result = await incremental_sync(db_session, ctx.id, previous_version_number=1)
    assert result.success
    assert result.knowledge_items_created == 2
    assert len(result.changes) == 2
    change_names = {c.entity_name for c in result.changes}
    assert "Django" in change_names
    assert "PostgreSQL" in change_names


@pytest.mark.asyncio
async def test_sync_detects_new_dependencies(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Django", "Python"),
        dependency_view=_dep_view(),
    )
    db_session.add(ctx)

    cv1 = ContextVersion(
        context=ctx,
        version_number=1,
        technology_view=_view("Django", "Python"),
        dependency_view=_dep_view(),
    )
    db_session.add(cv1)

    ctx.dependency_view = _dep_view(("Django", "Python", "depends_on"))
    cv2 = ContextVersion(
        context=ctx,
        version_number=2,
        technology_view=_view("Django", "Python"),
        dependency_view=_dep_view(("Django", "Python", "depends_on")),
    )
    db_session.add(cv2)
    await db_session.commit()

    r1 = await incremental_sync(db_session, ctx.id)
    assert r1.success
    assert r1.knowledge_items_created == 2

    r2 = await incremental_sync(db_session, ctx.id, previous_version_number=1)
    assert r2.success
    assert r2.knowledge_items_created == 0
    assert r2.relationships_created == 1
    assert len(r2.changes) == 1
    assert r2.changes[0].change_type == "added"
    assert r2.changes[0].view_name == "dependency_view"


@pytest.mark.asyncio
async def test_sync_context_not_found(db_session):
    result = await incremental_sync(
        db_session, uuid.UUID("00000000-0000-0000-0000-000000000000")
    )
    assert not result.success
    assert any("not found" in e for e in result.errors)


@pytest.mark.asyncio
async def test_sync_with_previous_version_imports_only_new(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Python"),
    )
    db_session.add(ctx)

    cv1 = ContextVersion(
        context=ctx,
        version_number=1,
        technology_view=_view("Python"),
    )
    db_session.add(cv1)
    await db_session.commit()

    r1 = await incremental_sync(db_session, ctx.id)
    assert r1.success
    assert r1.knowledge_items_created == 1

    ctx.technology_view = _view("Python", "Django", "FastAPI")
    cv2 = ContextVersion(
        context=ctx,
        version_number=2,
        technology_view=_view("Python", "Django", "FastAPI"),
    )
    db_session.add(cv2)
    await db_session.commit()

    result = await incremental_sync(db_session, ctx.id, previous_version_number=1)
    assert result.success
    assert result.knowledge_items_created == 2
    assert result.current_version_number == 2

    items = (
        await db_session.execute(
            text("SELECT title FROM knowledge_item ORDER BY title")
        )
    ).all()
    titles = {r[0] for r in items}
    assert "Python" in titles
    assert "Django" in titles
    assert "FastAPI" in titles


@pytest.mark.asyncio
async def test_sync_uses_multiple_context_versions(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_view("Go"),
    )
    db_session.add(ctx)

    cv1 = ContextVersion(
        context=ctx,
        version_number=1,
        technology_view=_view("Go"),
    )
    db_session.add(cv1)

    ctx.technology_view = _view("Go", "Rust")
    cv2 = ContextVersion(
        context=ctx,
        version_number=2,
        technology_view=_view("Go", "Rust"),
    )
    db_session.add(cv2)

    ctx.technology_view = _view("Go", "Rust", "C++")
    cv3 = ContextVersion(
        context=ctx,
        version_number=3,
        technology_view=_view("Go", "Rust", "C++"),
    )
    db_session.add(cv3)
    await db_session.commit()

    result = await incremental_sync(db_session, ctx.id, previous_version_number=2)
    assert result.success
    assert result.knowledge_items_created == 1
    assert len(result.changes) == 1
    assert result.changes[0].entity_name == "C++"

    result2 = await incremental_sync(db_session, ctx.id, previous_version_number=1)
    assert result2.knowledge_items_created == 1
    assert result2.changes[0].entity_name == "Rust"
