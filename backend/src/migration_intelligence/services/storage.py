import uuid
from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import (
    KnowledgeItem,
    KnowledgeVersion,
)
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemUpdate,
)


class KnowledgeStorage(ABC):
    @abstractmethod
    async def create(self, data: KnowledgeItemCreate) -> KnowledgeItem: ...

    @abstractmethod
    async def get(self, id: uuid.UUID) -> KnowledgeItem | None: ...

    @abstractmethod
    async def update(
        self, id: uuid.UUID, data: KnowledgeItemUpdate
    ) -> KnowledgeItem | None: ...

    @abstractmethod
    async def delete(self, id: uuid.UUID) -> bool: ...

    @abstractmethod
    async def search(
        self,
        *,
        filters: dict | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[KnowledgeItem], int]: ...

    @abstractmethod
    async def create_version(
        self,
        knowledge_item_id: uuid.UUID,
        version_number: int,
        snapshot: dict,
        change_summary: str | None = None,
    ) -> KnowledgeVersion: ...

    @abstractmethod
    async def get_version_history(
        self,
        knowledge_item_id: uuid.UUID,
    ) -> list[KnowledgeVersion]: ...

    @abstractmethod
    async def get_version(
        self,
        knowledge_item_id: uuid.UUID,
        version_number: int,
    ) -> KnowledgeVersion | None: ...

    @abstractmethod
    async def get_latest_version_number(
        self,
        knowledge_item_id: uuid.UUID,
    ) -> int: ...


class SqlAlchemyKnowledgeStorage(KnowledgeStorage):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: KnowledgeItemCreate) -> KnowledgeItem:
        item = KnowledgeItem(**data.model_dump())
        self.session.add(item)
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def get(self, id: uuid.UUID) -> KnowledgeItem | None:
        return await self.session.get(KnowledgeItem, id)

    async def update(
        self, id: uuid.UUID, data: KnowledgeItemUpdate
    ) -> KnowledgeItem | None:
        item = await self.session.get(KnowledgeItem, id)
        if item is None:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def delete(self, id: uuid.UUID) -> bool:
        item = await self.session.get(KnowledgeItem, id)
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
    ) -> tuple[list[KnowledgeItem], int]:
        query = select(KnowledgeItem)
        count_query = select(func.count()).select_from(KnowledgeItem)

        if filters:
            for field, value in filters.items():
                if value is None:
                    continue
                if field.endswith("_in") and hasattr(KnowledgeItem, field[:-3]):
                    column = getattr(KnowledgeItem, field[:-3])
                    query = query.where(column.in_(value))
                    count_query = count_query.where(column.in_(value))
                elif hasattr(KnowledgeItem, field):
                    column = getattr(KnowledgeItem, field)
                    query = query.where(column == value)
                    count_query = count_query.where(column == value)

        total = await self.session.scalar(count_query)
        if total is None:
            total = 0

        result = await self.session.execute(query.offset(offset).limit(limit))
        items = list(result.scalars().all())

        return items, total

    async def create_version(
        self,
        knowledge_item_id: uuid.UUID,
        version_number: int,
        snapshot: dict,
        change_summary: str | None = None,
    ) -> KnowledgeVersion:
        version = KnowledgeVersion(
            knowledge_item_id=knowledge_item_id,
            version_number=version_number,
            change_summary=change_summary,
            **snapshot,
        )
        self.session.add(version)
        await self.session.commit()
        await self.session.refresh(version)
        return version

    async def get_version_history(
        self,
        knowledge_item_id: uuid.UUID,
    ) -> list[KnowledgeVersion]:
        query = (
            select(KnowledgeVersion)
            .where(KnowledgeVersion.knowledge_item_id == knowledge_item_id)
            .order_by(KnowledgeVersion.version_number.desc())
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_version(
        self,
        knowledge_item_id: uuid.UUID,
        version_number: int,
    ) -> KnowledgeVersion | None:
        query = select(KnowledgeVersion).where(
            KnowledgeVersion.knowledge_item_id == knowledge_item_id,
            KnowledgeVersion.version_number == version_number,
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_latest_version_number(
        self,
        knowledge_item_id: uuid.UUID,
    ) -> int:
        query = select(
            func.coalesce(func.max(KnowledgeVersion.version_number), 0)
        ).where(KnowledgeVersion.knowledge_item_id == knowledge_item_id)
        result = await self.session.scalar(query)
        return result if result is not None else 0
