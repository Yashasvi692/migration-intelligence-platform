from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import text

from migration_intelligence.config import settings
from migration_intelligence.core.database import engine
from migration_intelligence.schemas.common import (
    ErrorDetail,
    StandardResponse,
)
from migration_intelligence.services.auth import (
    Permission,
    User,
    require_permission,
)
from migration_intelligence.services.metrics import metrics_collector

router = APIRouter(prefix="/api/v1/admin", tags=["Administration"])

_feature_flags: dict[str, bool] = {
    "workflows_enabled": True,
    "file_upload_enabled": True,
    "metrics_enabled": True,
    "audit_logging_enabled": True,
    "maintenance_mode": False,
}

_runtime_config: dict[str, Any] = {
    "max_upload_size_mb": 10,
    "job_timeout_seconds": 300,
    "workflow_retry_attempts": 3,
    "session_timeout_minutes": 60,
    "log_level": "INFO",
}


@router.get("/health", response_model=StandardResponse[dict])
async def health_check(request: Request):
    db_healthy = False
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            db_healthy = True
    except Exception:
        db_healthy = False

    healthy = db_healthy
    return StandardResponse[dict](
        data={
            "status": "healthy" if healthy else "degraded",
            "version": "0.1.0",
            "environment": settings.environment,
            "database": "connected" if db_healthy else "disconnected",
            "debug": settings.debug,
        },
    )


@router.get("/config", response_model=StandardResponse[dict])
async def get_runtime_config(
    current_user: Annotated[User, Depends(require_permission(Permission.CONFIG_READ))],
):
    return StandardResponse[dict](
        data={
            "runtime_config": _runtime_config,
            "feature_flags": _feature_flags,
        },
    )


@router.put("/config", response_model=StandardResponse[dict])
async def update_runtime_config(
    config: dict[str, Any],
    current_user: Annotated[User, Depends(require_permission(Permission.CONFIG_WRITE))],
):
    valid_keys = set(_runtime_config.keys()) | set(_feature_flags.keys())
    for key, value in config.items():
        if key in _runtime_config:
            _runtime_config[key] = value
        elif key in _feature_flags:
            _feature_flags[key] = bool(value)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorDetail(
                    code="INVALID_CONFIG_KEY",
                    message=f"Unknown configuration key: {key}. "
                    f"Valid keys: {', '.join(sorted(valid_keys))}",
                ).model_dump(),
            )
    return StandardResponse[dict](
        data={
            "runtime_config": _runtime_config,
            "feature_flags": _feature_flags,
        },
    )


@router.get("/metrics", response_model=StandardResponse[dict])
async def get_metrics(
    current_user: Annotated[User, Depends(require_permission(Permission.METRICS_READ))],
):
    snapshot = metrics_collector.get_snapshot()
    return StandardResponse[dict](data=snapshot)
