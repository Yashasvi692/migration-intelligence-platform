from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from migration_intelligence.schemas.common import (
    ListResponse,
    StandardResponse,
)
from migration_intelligence.services.audit_log import audit_log_service
from migration_intelligence.services.auth import (
    Permission,
    User,
    require_permission,
)

require_admin = require_permission(Permission.ADMIN_ACCESS)

router = APIRouter(prefix="/api/v1/audit", tags=["Audit"])


@router.get("/logs", response_model=StandardResponse[ListResponse[dict]])
async def get_audit_logs(
    current_user: Annotated[User, Depends(require_admin)],
    actor: str | None = Query(None),
    action: str | None = Query(None),
    resource_type: str | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
):
    entries = audit_log_service.search(
        actor=actor,
        action=action,
        resource_type=resource_type,
        limit=limit,
    )
    items = [
        {
            "id": e.id,
            "timestamp": e.timestamp.isoformat(),
            "actor": e.actor,
            "action": e.action,
            "resource_type": e.resource_type,
            "resource_id": e.resource_id,
            "details": e.details,
            "ip_address": e.ip_address,
            "success": e.success,
        }
        for e in entries
    ]
    return StandardResponse[ListResponse[dict]](
        data=ListResponse[dict](
            items=items,
            total=len(items),
        ),
    )


@router.get("/stats", response_model=StandardResponse[dict])
async def get_audit_stats(
    current_user: Annotated[User, Depends(require_admin)],
):
    stats = audit_log_service.get_stats()
    return StandardResponse[dict](data=stats)
