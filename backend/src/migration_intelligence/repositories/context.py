import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.context import Context, ContextVersion
from migration_intelligence.schemas.context import ContextCreate, ContextUpdate


class ContextRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: ContextCreate) -> Context:
        context = Context(**data.model_dump())
        self.session.add(context)
        await self.session.commit()
        await self.session.refresh(context)
        return context

    async def get(self, id: uuid.UUID) -> Context | None:
        return await self.session.get(Context, id)

    async def update(self, id: uuid.UUID, data: ContextUpdate) -> Context | None:
        context = await self.session.get(Context, id)
        if context is None:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(context, key, value)
        await self.session.commit()
        await self.session.refresh(context)
        return context

    async def delete(self, id: uuid.UUID) -> bool:
        context = await self.session.get(Context, id)
        if context is None:
            return False
        await self.session.delete(context)
        await self.session.commit()
        return True

    async def search(
        self,
        *,
        filters: dict | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[Context], int]:
        query = select(Context)
        count_query = select(func.count()).select_from(Context)

        if filters:
            for field, value in filters.items():
                if hasattr(Context, field) and value is not None:
                    column = getattr(Context, field)
                    query = query.where(column == value)
                    count_query = count_query.where(column == value)

        total = await self.session.scalar(count_query)
        if total is None:
            total = 0

        result = await self.session.execute(query.offset(offset).limit(limit))
        contexts = list(result.scalars().all())

        return contexts, total

    async def get_version(
        self, context_id: uuid.UUID, version_number: int
    ) -> ContextVersion | None:
        stmt = select(ContextVersion).where(
            ContextVersion.context_id == context_id,
            ContextVersion.version_number == version_number,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_version_history(self, context_id: uuid.UUID) -> list[ContextVersion]:
        stmt = (
            select(ContextVersion)
            .where(ContextVersion.context_id == context_id)
            .order_by(ContextVersion.version_number)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
