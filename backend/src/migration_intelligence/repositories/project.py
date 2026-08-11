import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from migration_intelligence.models.project import Project
from migration_intelligence.schemas.project import ProjectCreate, ProjectUpdate


class ProjectRepository:
    _LOAD_OPTIONS = [
        selectinload(Project.contexts),
        selectinload(Project.migration_intelligences),
    ]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: ProjectCreate) -> Project:
        project = Project(**data.model_dump())
        self.session.add(project)
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def get(self, id: uuid.UUID) -> Project | None:
        stmt = select(Project).options(*self._LOAD_OPTIONS).where(Project.id == id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, id: uuid.UUID, data: ProjectUpdate) -> Project | None:
        project = await self.session.get(Project, id)
        if project is None:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(project, key, value)
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def delete(self, id: uuid.UUID) -> bool:
        project = await self.session.get(Project, id)
        if project is None:
            return False
        await self.session.delete(project)
        await self.session.commit()
        return True

    async def search(
        self,
        *,
        filters: dict | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[Project], int]:
        query = select(Project).options(*self._LOAD_OPTIONS)
        count_query = select(func.count()).select_from(Project)

        if filters:
            for field, value in filters.items():
                if hasattr(Project, field) and value is not None:
                    column = getattr(Project, field)
                    query = query.where(column == value)
                    count_query = count_query.where(column == value)

        total = await self.session.scalar(count_query)
        if total is None:
            total = 0

        result = await self.session.execute(
            query.order_by(Project.updated_at.desc()).offset(offset).limit(limit)
        )
        projects = list(result.scalars().all())

        return projects, total
