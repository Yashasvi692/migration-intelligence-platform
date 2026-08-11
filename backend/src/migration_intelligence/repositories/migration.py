import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.intelligence import MigrationIntelligence
from migration_intelligence.schemas.intelligence import (
    MigrationIntelligenceCreate,
    MigrationIntelligenceUpdate,
)


class MigrationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: MigrationIntelligenceCreate) -> MigrationIntelligence:
        item = MigrationIntelligence(**data.model_dump())
        self.session.add(item)
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def get(self, id: uuid.UUID) -> MigrationIntelligence | None:
        return await self.session.get(MigrationIntelligence, id)

    async def update(
        self, id: uuid.UUID, data: MigrationIntelligenceUpdate
    ) -> MigrationIntelligence | None:
        item = await self.session.get(MigrationIntelligence, id)
        if item is None:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def delete(self, id: uuid.UUID) -> bool:
        item = await self.session.get(MigrationIntelligence, id)
        if item is None:
            return False
        await self.session.delete(item)
        await self.session.commit()
        return True

    async def search(
        self,
        *,
        filters: dict | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[MigrationIntelligence], int]:
        query = select(MigrationIntelligence)
        count_query = select(func.count()).select_from(MigrationIntelligence)

        if filters:
            for field, value in filters.items():
                if hasattr(MigrationIntelligence, field) and value is not None:
                    column = getattr(MigrationIntelligence, field)
                    query = query.where(column == value)
                    count_query = count_query.where(column == value)

        total = await self.session.scalar(count_query)
        if total is None:
            total = 0

        result = await self.session.execute(query.offset(offset).limit(limit))
        items = list(result.scalars().all())

        return items, total
