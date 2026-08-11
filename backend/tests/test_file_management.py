import os

import pytest
from migration_intelligence.services.file_management import (
    FileCategory,
    FileManagementService,
    FileValidationError,
)


@pytest.fixture
def admin_token(client):
    resp = client.post(
        "/api/v1/auth/login",
        params={"username": "admin", "password": "admin"},
    )
    return resp.json()["data"]["token"]


@pytest.fixture
def project_id(client):
    resp = client.post("/api/v1/projects", json={"name": "File Test"})
    return resp.json()["data"]["id"]


class TestFileManagementAPI:
    def test_upload_file(self, client, admin_token, project_id):
        response = client.post(
            f"/api/v1/files/upload/{project_id}?category=source",
            files={"file": ("test.py", b"print('hello')", "text/x-python")},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["filename"] == "test.py"

    def test_upload_invalid_extension(self, client, admin_token, project_id):
        response = client.post(
            f"/api/v1/files/upload/{project_id}?category=source",
            files={"file": ("test.exe", b"binary", "application/octet-stream")},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 400

    def test_upload_unauthorized(self, client, project_id):
        response = client.post(
            f"/api/v1/files/upload/{project_id}?category=source",
            files={"file": ("test.py", b"code")},
        )
        assert response.status_code == 401

    def test_get_file_not_found(self, client, admin_token):
        response = client.get(
            "/api/v1/files/nonexistent?filename=test.py",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 404


class TestFileManagementServiceUnit:
    def test_validate_valid_file(self):
        service = FileManagementService()
        service.validate_file("test.py", b"print('hello')")

    def test_validate_invalid_extension(self):
        service = FileManagementService()
        with pytest.raises(FileValidationError):
            service.validate_file("test.exe", b"binary")

    def test_validate_oversized_file(self):
        service = FileManagementService()
        with pytest.raises(FileValidationError):
            service.validate_file("test.py", b"x" * (10 * 1024 * 1024 + 1))

    @pytest.mark.asyncio
    async def test_store_and_delete(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            service = FileManagementService(storage_path=tmpdir)
            import uuid

            pid = uuid.uuid4()
            result = await service.store_file(
                pid, "test.py", b"content", FileCategory.SOURCE
            )
            assert result["filename"] == "test.py"
            assert result["category"] == "source"

            path = service.get_file_path(result["file_id"], "test.py")
            assert path is not None
            assert os.path.exists(path)

            deleted = service.delete_file(result["file_id"], "test.py")
            assert deleted is True

    @pytest.mark.asyncio
    async def test_cleanup(self):
        import tempfile
        import time

        with tempfile.TemporaryDirectory() as tmpdir:
            service = FileManagementService(storage_path=tmpdir)
            import uuid

            pid = uuid.uuid4()
            result = await service.store_file(
                pid, "old.py", b"old", FileCategory.SOURCE
            )
            old_mtime = time.time() - 3600
            os.utime(result["path"], (old_mtime, old_mtime))
            removed = service.cleanup_expired(retention_hours=0)
            assert removed >= 1
