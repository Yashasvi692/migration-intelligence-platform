import uuid

import pytest
from migration_intelligence.repositories.evidence import EvidenceRepository
from migration_intelligence.schemas.evidence import (
    EvidenceRecordCreate,
    EvidenceRecordUpdate,
)


@pytest.fixture
def tag() -> str:
    return uuid.uuid4().hex


@pytest.mark.asyncio
async def test_repository_create(db_session):
    repo = EvidenceRepository(db_session)
    data = EvidenceRecordCreate(
        source_type="documentation",
        source_identifier="DOC-001",
        source_title="Test Evidence",
    )
    record = await repo.create(data)

    assert record.id is not None
    assert isinstance(record.id, uuid.UUID)
    assert record.source_type == "documentation"
    assert record.source_identifier == "DOC-001"
    assert record.source_title == "Test Evidence"


@pytest.mark.asyncio
async def test_repository_get(db_session):
    repo = EvidenceRepository(db_session)
    data = EvidenceRecordCreate(
        source_type="api",
        source_identifier="API-001",
        source_title="Get Test",
    )
    created = await repo.create(data)

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.source_title == "Get Test"


@pytest.mark.asyncio
async def test_repository_get_not_found(db_session):
    repo = EvidenceRepository(db_session)
    fetched = await repo.get(uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_update(db_session):
    repo = EvidenceRepository(db_session)
    data = EvidenceRecordCreate(
        source_type="doc",
        source_identifier="DOC-002",
        source_title="Original",
    )
    record = await repo.create(data)

    update = EvidenceRecordUpdate(
        source_title="Updated",
        confidence=0.95,
    )
    updated = await repo.update(record.id, update)

    assert updated is not None
    assert updated.source_title == "Updated"
    assert updated.confidence == 0.95


@pytest.mark.asyncio
async def test_repository_update_not_found(db_session):
    repo = EvidenceRepository(db_session)
    update = EvidenceRecordUpdate(source_title="NotFound")
    result = await repo.update(uuid.uuid4(), update)
    assert result is None


@pytest.mark.asyncio
async def test_repository_delete(db_session):
    repo = EvidenceRepository(db_session)
    data = EvidenceRecordCreate(
        source_type="doc",
        source_identifier="DOC-003",
        source_title="Delete Me",
    )
    record = await repo.create(data)

    deleted = await repo.delete(record.id)
    assert deleted is True

    fetched = await repo.get(record.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_repository_delete_not_found(db_session):
    repo = EvidenceRepository(db_session)
    result = await repo.delete(uuid.uuid4())
    assert result is False


@pytest.mark.asyncio
async def test_repository_search_with_filters(db_session, tag):
    repo = EvidenceRepository(db_session)
    await repo.create(
        EvidenceRecordCreate(
            source_type=f"type_a_{tag}",
            source_identifier=f"ID-{tag}-1",
            source_title="A",
        )
    )
    await repo.create(
        EvidenceRecordCreate(
            source_type=f"type_b_{tag}",
            source_identifier=f"ID-{tag}-2",
            source_title="B",
        )
    )

    records, total = await repo.search(filters={"source_type": f"type_a_{tag}"})
    assert total == 1
    assert len(records) == 1


@pytest.mark.asyncio
async def test_repository_search_pagination(db_session, tag):
    repo = EvidenceRepository(db_session)
    for i in range(5):
        await repo.create(
            EvidenceRecordCreate(
                source_type=f"page_{tag}",
                source_identifier=f"P-{tag}-{i}",
                source_title=f"Item {i}",
            )
        )

    records, total = await repo.search(
        filters={"source_identifier": f"P-{tag}-0"},
        offset=0,
        limit=10,
    )
    assert total == 1
    assert len(records) == 1


@pytest.mark.asyncio
async def test_repository_search_filter_and_pagination(db_session, tag):
    repo = EvidenceRepository(db_session)
    await repo.create(
        EvidenceRecordCreate(
            source_type=f"common_{tag}",
            source_identifier=f"ID-{tag}-1",
            source_title="One",
        )
    )
    await repo.create(
        EvidenceRecordCreate(
            source_type=f"common_{tag}",
            source_identifier=f"ID-{tag}-2",
            source_title="Two",
        )
    )
    await repo.create(
        EvidenceRecordCreate(
            source_type=f"other_{tag}",
            source_identifier=f"ID-{tag}-3",
            source_title="Three",
        )
    )

    records, total = await repo.search(
        filters={"source_type": f"common_{tag}"},
        offset=0,
        limit=10,
    )
    assert total == 2
    assert len(records) == 2


@pytest.mark.asyncio
async def test_repository_search_filter_no_match(db_session, tag):
    repo = EvidenceRepository(db_session)

    records, total = await repo.search(filters={"source_type": f"no_match_{tag}"})
    assert total == 0
    assert records == []


@pytest.mark.asyncio
async def test_repository_transactional_consistency(db_session):
    repo = EvidenceRepository(db_session)
    rec_a = await repo.create(
        EvidenceRecordCreate(
            source_type="doc",
            source_identifier="TX-1",
            source_title="A",
        )
    )
    rec_b = await repo.create(
        EvidenceRecordCreate(
            source_type="doc",
            source_identifier="TX-2",
            source_title="B",
        )
    )

    fetched_a = await repo.get(rec_a.id)
    fetched_b = await repo.get(rec_b.id)
    assert fetched_a is not None
    assert fetched_b is not None
    assert fetched_a.source_title == "A"
    assert fetched_b.source_title == "B"
