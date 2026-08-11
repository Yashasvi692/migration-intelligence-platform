import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.persona import PersonaIntelligence
from migration_intelligence.schemas.persona import (
    PersonaIntelligenceCreate,
    PersonaIntelligenceUpdate,
)


class PersonaRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: PersonaIntelligenceCreate) -> PersonaIntelligence:
        item = PersonaIntelligence(**data.model_dump())
        self.session.add(item)
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def get(self, id: uuid.UUID) -> PersonaIntelligence | None:
        return await self.session.get(PersonaIntelligence, id)

    async def update(
        self, id: uuid.UUID, data: PersonaIntelligenceUpdate
    ) -> PersonaIntelligence | None:
        item = await self.session.get(PersonaIntelligence, id)
        if item is None:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def delete(self, id: uuid.UUID) -> bool:
        item = await self.session.get(PersonaIntelligence, id)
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
    ) -> tuple[list[PersonaIntelligence], int]:
        query = select(PersonaIntelligence)
        count_query = select(func.count()).select_from(PersonaIntelligence)

        if filters:
            for field, value in filters.items():
                if hasattr(PersonaIntelligence, field) and value is not None:
                    column = getattr(PersonaIntelligence, field)
                    query = query.where(column == value)
                    count_query = count_query.where(column == value)

        total = await self.session.scalar(count_query)
        if total is None:
            total = 0

        result = await self.session.execute(query.offset(offset).limit(limit))
        items = list(result.scalars().all())

        return items, total
