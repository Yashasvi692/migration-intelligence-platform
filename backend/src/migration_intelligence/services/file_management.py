from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession


class FileCategory(str, Enum):
    SOURCE = "source"
    CONFIGURATION = "configuration"
    DEPENDENCY = "dependency"
    DOCUMENTATION = "documentation"
    INFRASTRUCTURE = "infrastructure"
    REPORT = "report"
    OTHER = "other"


ALLOWED_EXTENSIONS: set[str] = {
    ".py",
    ".java",
    ".js",
    ".ts",
    ".xml",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".ini",
    ".cfg",
    ".properties",
    ".env",
    ".md",
    ".txt",
    ".csv",
    ".sql",
    ".sh",
    ".bat",
    ".ps1",
    ".gradle",
    ".mvn",
    ".csproj",
    ".sln",
    ".cs",
    ".go",
    ".rs",
    ".rb",
    ".php",
    ".vue",
    ".jsx",
    ".tsx",
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


class FileValidationError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class FileManagementService:
    def __init__(
        self,
        storage_path: str | None = None,
    ) -> None:
        self._storage_path = storage_path or os.path.join(
            os.getcwd(), "storage", "artifacts"
        )
        os.makedirs(self._storage_path, exist_ok=True)

    def validate_file(self, filename: str, content: bytes) -> None:
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise FileValidationError(
                f"File extension '{ext}' is not allowed. "
                f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )
        if len(content) > MAX_FILE_SIZE:
            raise FileValidationError(
                f"File size {len(content)} bytes exceeds maximum "
                f"of {MAX_FILE_SIZE} bytes"
            )

    async def store_file(
        self,
        project_id: uuid.UUID,
        filename: str,
        content: bytes,
        category: FileCategory,
        session: AsyncSession | None = None,
    ) -> dict[str, Any]:
        self.validate_file(filename, content)
        file_id = uuid.uuid4().hex
        safe_name = f"{file_id}_{filename}"
        file_path = os.path.join(self._storage_path, safe_name)
        with open(file_path, "wb") as f:
            f.write(content)
        return {
            "file_id": file_id,
            "filename": filename,
            "path": file_path,
            "size_bytes": len(content),
            "category": category.value,
            "stored_at": datetime.now(timezone.utc).isoformat(),
        }

    def get_file_path(self, file_id: str, filename: str) -> str | None:
        safe_name = f"{file_id}_{filename}"
        file_path = os.path.join(self._storage_path, safe_name)
        if os.path.exists(file_path):
            return file_path
        return None

    def delete_file(self, file_id: str, filename: str) -> bool:
        safe_name = f"{file_id}_{filename}"
        file_path = os.path.join(self._storage_path, safe_name)
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False

    def cleanup_expired(self, retention_hours: int = 24) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=retention_hours)
        removed = 0
        for fname in os.listdir(self._storage_path):
            fpath = os.path.join(self._storage_path, fname)
            if os.path.isfile(fpath):
                mtime = datetime.fromtimestamp(os.path.getmtime(fpath), tz=timezone.utc)
                if mtime < cutoff:
                    os.remove(fpath)
                    removed += 1
        return removed


file_management = FileManagementService()
