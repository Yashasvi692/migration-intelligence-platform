from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.schemas.common import ErrorDetail, StandardResponse
from migration_intelligence.services.auth import (
    Permission,
    User,
    require_permission,
)
from migration_intelligence.services.file_management import (
    FileCategory,
    FileValidationError,
    file_management,
)

router = APIRouter(prefix="/api/v1/files", tags=["File Management"])


@router.post(
    "/upload/{project_id}",
    response_model=StandardResponse[dict],
    status_code=status.HTTP_201_CREATED,
)
async def upload_file(
    project_id: uuid.UUID,
    file: UploadFile,
    category: FileCategory = FileCategory.OTHER,
    current_user: Annotated[
        User, Depends(require_permission(Permission.FILE_UPLOAD))
    ] = None,  # type: ignore
    db: Annotated[AsyncSession, Depends(get_db)] = None,  # type: ignore
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="INVALID_FILE",
                message="No filename provided",
            ).model_dump(),
        )
    content = await file.read()
    try:
        result = await file_management.store_file(
            project_id=project_id,
            filename=file.filename,
            content=content,
            category=category,
            session=db,
        )
    except FileValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorDetail(
                code="FILE_VALIDATION_ERROR",
                message=str(e),
            ).model_dump(),
        )
    return StandardResponse[dict](data=result)


@router.get(
    "/{file_id}",
    response_model=StandardResponse[dict],
)
async def get_file(
    file_id: str,
    filename: str,
    current_user: Annotated[
        User, Depends(require_permission(Permission.FILE_READ))
    ] = None,  # type: ignore
):
    path = file_management.get_file_path(file_id, filename)
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND",
                message="File not found",
            ).model_dump(),
        )
    return StandardResponse[dict](
        data={
            "file_id": file_id,
            "filename": filename,
            "path": path,
        },
    )


@router.delete(
    "/{file_id}",
    response_model=StandardResponse[dict],
)
async def delete_file(
    file_id: str,
    filename: str,
    current_user: Annotated[
        User, Depends(require_permission(Permission.FILE_DELETE))
    ] = None,  # type: ignore
):
    deleted = file_management.delete_file(file_id, filename)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND",
                message="File not found",
            ).model_dump(),
        )
    return StandardResponse[dict](data={"deleted": True})


@router.post(
    "/cleanup",
    response_model=StandardResponse[dict],
)
async def cleanup_files(
    retention_hours: int = 24,
    current_user: Annotated[
        User, Depends(require_permission(Permission.ADMIN_ACCESS))
    ] = None,  # type: ignore
):
    removed = file_management.cleanup_expired(retention_hours)
    return StandardResponse[dict](
        data={"removed": removed, "retention_hours": retention_hours},
    )
