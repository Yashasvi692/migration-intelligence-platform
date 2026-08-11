import os
import tempfile

os.environ.setdefault("APP_ENV", "test")

_test_db = os.path.join(tempfile.gettempdir(), f"mip_test_{os.getpid()}.db")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_test_db}"

import pytest
from fastapi.testclient import TestClient
from migration_intelligence.main import app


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
def client():
    with TestClient(app) as c:
        yield c
