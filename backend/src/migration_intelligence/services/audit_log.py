from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass
class AuditEntry:
    id: str
    timestamp: datetime
    actor: str
    action: str
    resource_type: str
    resource_id: str | None
    details: dict[str, Any]
    ip_address: str | None
    success: bool


class AuditLogService:
    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def log(
        self,
        actor: str,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
        success: bool = True,
    ) -> AuditEntry:
        entry = AuditEntry(
            id=uuid.uuid4().hex,
            timestamp=datetime.now(timezone.utc),
            actor=actor,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=ip_address,
            success=success,
        )
        self._entries.append(entry)
        return entry

    def search(
        self,
        actor: str | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        limit: int = 100,
    ) -> list[AuditEntry]:
        results = list(self._entries)
        if actor:
            results = [e for e in results if e.actor == actor]
        if action:
            results = [e for e in results if e.action == action]
        if resource_type:
            results = [e for e in results if e.resource_type == resource_type]
        results.sort(key=lambda e: e.timestamp, reverse=True)
        return results[:limit]

    def get_stats(self) -> dict[str, Any]:
        if not self._entries:
            return {"total_entries": 0, "unique_actors": 0, "actions": {}}
        action_counts: dict[str, int] = {}
        for entry in self._entries:
            action_counts[entry.action] = action_counts.get(entry.action, 0) + 1
        return {
            "total_entries": len(self._entries),
            "unique_actors": len({e.actor for e in self._entries}),
            "actions": action_counts,
        }


audit_log_service = AuditLogService()
