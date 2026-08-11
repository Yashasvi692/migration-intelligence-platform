from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from migration_intelligence.schemas.common import ErrorDetail, StandardResponse
from migration_intelligence.services.auth import (
    User,
    auth_service,
    get_current_user,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/login", response_model=StandardResponse[dict])
async def login(username: str, password: str):
    user = auth_service.authenticate(username, password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorDetail(
                code="AUTH_FAILED",
                message="Invalid username or password",
            ).model_dump(),
        )
    token = auth_service.create_token(user)
    return StandardResponse[dict](
        data={
            "token": token,
            "token_type": "bearer",
            "username": user.username,
            "role": user.role.value,
            "permissions": sorted(p.value for p in user.permissions),
        },
    )


@router.get("/me", response_model=StandardResponse[dict])
async def get_me(
    current_user: Annotated[User | None, Depends(get_current_user)],
):
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorDetail(
                code="NOT_AUTHENTICATED",
                message="Not authenticated",
            ).model_dump(),
        )
    return StandardResponse[dict](
        data={
            "id": current_user.id,
            "username": current_user.username,
            "role": current_user.role.value,
            "permissions": sorted(p.value for p in current_user.permissions),
        },
    )
