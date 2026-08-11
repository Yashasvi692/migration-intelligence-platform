import uuid

import pytest
from migration_intelligence.models.knowledge import KnowledgeCategory
from migration_intelligence.models.project import ProjectStatus
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.repositories.project import ProjectRepository
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.schemas.project import ProjectCreate


@pytest.mark.asyncio
async def test_bulk_create_projects(db_session):
    repo = ProjectRepository(db_session)
    count = 50
    tag = uuid.uuid4().hex
    for i in range(count):
        await repo.create(
            ProjectCreate(
                name="perf_project",
                current_technology=f"bulk_tech_{tag}",
                priority=i,
            )
        )
    projects, total = await repo.search(
        filters={"current_technology": f"bulk_tech_{tag}"},
        offset=0,
        limit=1000,
    )
    assert total == count
    assert len(projects) == count


@pytest.mark.asyncio
async def test_bulk_create_knowledge_items(db_session):
    repo = KnowledgeRepository(db_session)
    count = 50
    tag = uuid.uuid4().hex
    for i in range(count):
        await repo.create(
            KnowledgeItemCreate(
                title=f"perf_knowledge_{i}",
                knowledge_category=KnowledgeCategory.TECHNOLOGY,
                description=f"bulk_desc_{tag}",
            )
        )
    items, total = await repo.search(
        filters={"description": f"bulk_desc_{tag}"},
        offset=0,
        limit=1000,
    )
    assert total == count
    assert len(items) == count


@pytest.mark.asyncio
async def test_search_pagination_large_dataset(db_session):
    repo = ProjectRepository(db_session)
    tag = uuid.uuid4().hex
    total_count = 25
    for i in range(total_count):
        await repo.create(
            ProjectCreate(
                name=f"paginate_{tag}_{i}",
                current_technology=f"tech_{tag}",
            )
        )

    page, total = await repo.search(
        filters={"current_technology": f"tech_{tag}"},
        offset=0,
        limit=10,
    )
    assert total == total_count
    assert len(page) == 10

    page2, total2 = await repo.search(
        filters={"current_technology": f"tech_{tag}"},
        offset=10,
        limit=10,
    )
    assert total2 == total_count
    assert len(page2) == 10

    names = {p.name for p in page}
    names2 = {p.name for p in page2}
    assert names.isdisjoint(names2)


@pytest.mark.asyncio
async def test_mixed_crud_operations(db_session):
    repo = ProjectRepository(db_session)
    tag = uuid.uuid4().hex
    project = await repo.create(ProjectCreate(name=f"mixed_{tag}"))
    assert project.status == ProjectStatus.CREATED

    from migration_intelligence.schemas.project import ProjectUpdate

    updated = await repo.update(
        project.id,
        ProjectUpdate(status=ProjectStatus.ACTIVE),
    )
    assert updated is not None
    assert updated.status == ProjectStatus.ACTIVE

    fetched = await repo.get(project.id)
    assert fetched is not None
    assert fetched.id == project.id

    deleted = await repo.delete(project.id)
    assert deleted is True

    not_found = await repo.get(project.id)
    assert not_found is None
