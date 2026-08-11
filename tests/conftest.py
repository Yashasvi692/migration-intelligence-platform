import os
import tempfile

_test_db = os.path.join(tempfile.gettempdir(), f"mip_test_{os.getpid()}.db")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_test_db}"

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from migration_intelligence.core.database import (
    async_session_factory,
    init_db,
)
from migration_intelligence.main import create_app


def _cleanup_test_db() -> None:
    for suffix in ["", "-wal", "-shm"]:
        path = _test_db + suffix
        if os.path.exists(path):
            os.remove(path)


@pytest.fixture(scope="session", autouse=True)
def auto_cleanup_test_db():
    yield
    _cleanup_test_db()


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
