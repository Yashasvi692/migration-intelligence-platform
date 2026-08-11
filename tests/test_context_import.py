import json
import uuid

import pytest
import pytest_asyncio
from migration_intelligence.models.context import Context
from migration_intelligence.models.project import Project
from migration_intelligence.services.context_import import (
    import_context,
    validate_context_for_import,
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


def _make_technology_view(*names):
    items = []
    for n in names:
        if isinstance(n, str):
            items.append({"canonical_name": n, "category": "programming_language"})
        else:
            items.append(n)
    return json.dumps(items)


def _make_dependency_view(*pairs):
    items = []
    for src, tgt, dep_type in pairs:
        items.append(
            {"source_entity": src, "target_entity": tgt, "dependency_type": dep_type}
        )
    return json.dumps(items)


@pytest_asyncio.fixture
async def project(db_session):
    p = Project(name="Import Test Project")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    return p


_NONEXISTENT = uuid.UUID("00000000-0000-0000-0000-000000000000")


@pytest.mark.asyncio
async def test_validate_valid_context(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_make_technology_view("Python", "Django"),
        dependency_view=_make_dependency_view(("Django", "Python", "depends_on")),
    )
    db_session.add(ctx)
    await db_session.commit()

    validation = await validate_context_for_import(db_session, ctx.id)
    assert validation.is_valid
    assert len(validation.view_validations) >= 2


@pytest.mark.asyncio
async def test_validate_context_not_found(db_session):
    validation = await validate_context_for_import(db_session, _NONEXISTENT)
    assert not validation.is_valid


@pytest.mark.asyncio
async def test_validate_invalid_json_view(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view="not valid json",
    )
    db_session.add(ctx)
    await db_session.commit()

    validation = await validate_context_for_import(db_session, ctx.id)
    assert not validation.is_valid
    tech_v = [
        v for v in validation.view_validations if v.view_name == "technology_view"
    ]
    assert tech_v
    assert not tech_v[0].is_parsable


@pytest.mark.asyncio
async def test_import_technologies(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_make_technology_view("Python", "Django", "PostgreSQL"),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert result.success
    assert len(result.knowledge_items_created) == 3
    assert result.errors == []
    titles = {i.title for i in result.knowledge_items_created}
    assert titles == {"Python", "Django", "PostgreSQL"}


@pytest.mark.asyncio
async def test_import_technologies_creates_knowledge_items(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_make_technology_view("FastAPI", "Redis"),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert result.success

    items = (await db_session.execute(text("SELECT title FROM knowledge_item"))).all()
    titles = {r[0] for r in items}
    assert "FastAPI" in titles
    assert "Redis" in titles


@pytest.mark.asyncio
async def test_import_skips_duplicate_technologies(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_make_technology_view("Python", "Python"),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert result.success
    assert len(result.knowledge_items_created) == 1


@pytest.mark.asyncio
async def test_import_dependencies(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_make_technology_view("Django", "Python"),
        dependency_view=_make_dependency_view(("Django", "Python", "depends_on")),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert result.success
    assert len(result.knowledge_items_created) == 2
    assert len(result.relationships_created) == 1


@pytest.mark.asyncio
async def test_import_context_not_found(db_session):
    result = await import_context(db_session, _NONEXISTENT)
    assert not result.success
    assert any("not found" in e for e in result.errors)


@pytest.mark.asyncio
async def test_import_invalid_json_view(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view="not valid json",
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert not result.success
    assert any("expecting value" in e.lower() for e in result.errors)


@pytest.mark.asyncio
async def test_import_handles_unknown_category(db_session, project):
    ctx = Context(
        project_id=project.id,
        technology_view=_make_technology_view(
            {"canonical_name": "UnknownTech", "category": "unknown_category"}
        ),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert result.success
    assert any("unknown" in w.lower() for w in result.warnings)
    assert len(result.knowledge_items_created) == 1


@pytest.mark.asyncio
async def test_import_with_description(db_session, project):
    tech = {
        "canonical_name": "Python",
        "category": "programming_language",
        "description": "A high-level programming language",
    }
    ctx = Context(
        project_id=project.id,
        technology_view=json.dumps([tech]),
    )
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert result.success
    item = (
        await db_session.execute(
            text("SELECT description FROM knowledge_item WHERE title = 'Python'")
        )
    ).scalar()
    assert item == "A high-level programming language"


@pytest.mark.asyncio
async def test_import_empty_views(db_session, project):
    ctx = Context(project_id=project.id)
    db_session.add(ctx)
    await db_session.commit()

    result = await import_context(db_session, ctx.id)
    assert result.success
    assert result.knowledge_items_created == []
