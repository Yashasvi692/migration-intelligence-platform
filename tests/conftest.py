import asyncio
import os
from urllib.parse import urlparse

os.environ.setdefault("APP_ENV", "test")

_DEFAULT_DB_URL = (
    "postgresql+asyncpg://postgres:postgres@localhost:5432/migration_intelligence"
)


def _test_database_url() -> str:
    configured = os.environ.get("TEST_DATABASE_URL")
    if configured:
        return configured
    db_url = os.environ.get("DATABASE_URL", _DEFAULT_DB_URL)
    parsed = urlparse(db_url)
    dbname = parsed.path.lstrip("/") or "migration_intelligence"
    if not dbname.endswith("_test"):
        dbname = f"{dbname}_test"
    return parsed._replace(path=f"/{dbname}").geturl()


_test_url = _test_database_url()
os.environ["DATABASE_URL"] = _test_url

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from migration_intelligence.core.database import (
    async_session_factory,
    init_db,
)
from migration_intelligence.main import create_app


def _asyncpg_url(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(scheme="postgresql").geturl()


def _ensure_test_database() -> None:
    import asyncpg

    parsed = urlparse(_test_url)
    dbname = parsed.path.lstrip("/")
    maintenance = _asyncpg_url(parsed._replace(path="/postgres").geturl())

    async def _create() -> None:
        conn = await asyncpg.connect(maintenance)
        try:
            exists = await conn.fetchval(
                "SELECT 1 FROM pg_database WHERE datname = $1", dbname
            )
            if not exists:
                await conn.execute(f'CREATE DATABASE "{dbname}"')
        finally:
            await conn.close()

    asyncio.run(_create())


def _drop_all_tables() -> None:
    import asyncpg

    async def _drop() -> None:
        conn = await asyncpg.connect(_asyncpg_url(_test_url))
        try:
            rows = await conn.fetch(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )
            for row in rows:
                await conn.execute(f'DROP TABLE IF EXISTS "{row["tablename"]}" CASCADE')
        finally:
            await conn.close()

    asyncio.run(_drop())


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    _ensure_test_database()
    _drop_all_tables()
    yield


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest_asyncio.fixture
async def db_session():
    await init_db()
    async with async_session_factory() as session:
        yield session
