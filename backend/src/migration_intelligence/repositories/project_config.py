import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.project_config import ProjectConfiguration
from migration_intelligence.schemas.project_config import (
    ProjectConfigurationCreate,
    ProjectConfigurationUpdate,
)


class ProjectConfigurationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, project_id: uuid.UUID, data: ProjectConfigurationCreate
    ) -> ProjectConfiguration:
        config = ProjectConfiguration(
            project_id=project_id,
            source_technology=data.source_technology,
            target_technology=data.target_technology,
            source_version=data.source_version,
            target_version=data.target_version,
            migration_scope=data.migration_scope,
            preferences=data.preferences,
            settings=data.settings,
        )
        self.session.add(config)
        await self.session.commit()
        await self.session.refresh(config)
        return config

    async def get_by_project(
        self, project_id: uuid.UUID
    ) -> ProjectConfiguration | None:
        query = select(ProjectConfiguration).where(
            ProjectConfiguration.project_id == project_id
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def update(
        self, project_id: uuid.UUID, data: ProjectConfigurationUpdate
    ) -> ProjectConfiguration | None:
        config = await self.get_by_project(project_id)
        if config is None:
            return None
        update_data = data.model_dump(exclude_unset=True)
        if "preferences" in update_data:
            update_data["preferences"] = (
                update_data["preferences"] if update_data["preferences"] else None
            )
        if "settings" in update_data:
            update_data["settings"] = (
                update_data["settings"] if update_data["settings"] else None
            )
        for key, value in update_data.items():
            setattr(config, key, value)
        await self.session.commit()
        await self.session.refresh(config)
        return config

    async def delete(self, project_id: uuid.UUID) -> bool:
        config = await self.get_by_project(project_id)
        if config is None:
            return False
        await self.session.delete(config)
        await self.session.commit()
        return True
