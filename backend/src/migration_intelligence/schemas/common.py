from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginationInfo(BaseModel):
    offset: int = 0
    limit: int = 100
    total: int = 0


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | None = None


class StandardResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T | None = None
    error: ErrorDetail | None = None
    pagination: PaginationInfo | None = None
    request_id: str | None = None
    timestamp: datetime = datetime.now()


class ListResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    offset: int = 0
    limit: int = 100
