import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.project import Project, ProjectStatus


class LifecycleValidationError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


VALID_TRANSITIONS: dict[ProjectStatus, set[ProjectStatus]] = {
    ProjectStatus.CREATED: {ProjectStatus.ACTIVE, ProjectStatus.ARCHIVED},
    ProjectStatus.ACTIVE: {
        ProjectStatus.ANALYZED,
        ProjectStatus.ARCHIVED,
        ProjectStatus.CREATED,
    },
    ProjectStatus.ANALYZED: {
        ProjectStatus.COMPLETED,
        ProjectStatus.ACTIVE,
        ProjectStatus.ARCHIVED,
    },
    ProjectStatus.COMPLETED: {ProjectStatus.ARCHIVED, ProjectStatus.ACTIVE},
    ProjectStatus.ARCHIVED: {ProjectStatus.ACTIVE},
}


def validate_transition(current: ProjectStatus, target: ProjectStatus) -> None:
    if current == target:
        return
    allowed = VALID_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise LifecycleValidationError(
            f"Cannot transition from {current.value} to {target.value}. "
            f"Allowed transitions from {current.value}: "
            f"{', '.join(s.value for s in allowed) if allowed else 'none'}"
        )


class ProjectLifecycleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def transition(
        self, project_id: uuid.UUID, target_status: ProjectStatus
    ) -> Project:
        project = await self.session.get(Project, project_id)
        if project is None:
            raise LifecycleValidationError("Project not found")

        validate_transition(project.status, target_status)
        project.status = target_status

        if target_status == ProjectStatus.COMPLETED:
            project.completed_at = datetime.now(timezone.utc)
        elif target_status == ProjectStatus.ACTIVE and project.completed_at:
            project.completed_at = None

        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def archive(self, project_id: uuid.UUID) -> Project:
        return await self.transition(project_id, ProjectStatus.ARCHIVED)

    async def get_history(self, project_id: uuid.UUID) -> list[dict]:
        project = await self.session.get(Project, project_id)
        if project is None:
            raise LifecycleValidationError("Project not found")
        return [
            {
                "status": project.status.value,
                "updated_at": project.updated_at.isoformat()
                if project.updated_at
                else None,
                "completed_at": project.completed_at.isoformat()
                if project.completed_at
                else None,
            }
        ]
