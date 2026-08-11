import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.knowledge import KnowledgeItem
from migration_intelligence.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemUpdate,
)
from migration_intelligence.services.storage import (
    KnowledgeStorage,
    SqlAlchemyKnowledgeStorage,
)


class KnowledgeRepository:
    def __init__(
        self,
        session: AsyncSession | None = None,
        storage: KnowledgeStorage | None = None,
    ) -> None:
        if storage is not None:
            self._storage = storage
        elif session is not None:
            self._storage = SqlAlchemyKnowledgeStorage(session)
        else:
            raise TypeError("KnowledgeRepository requires session or storage")

    async def create(self, data: KnowledgeItemCreate) -> KnowledgeItem:
        return await self._storage.create(data)

    async def get(self, id: uuid.UUID) -> KnowledgeItem | None:
        return await self._storage.get(id)

    async def update(
        self, id: uuid.UUID, data: KnowledgeItemUpdate
    ) -> KnowledgeItem | None:
        return await self._storage.update(id, data)

    async def delete(self, id: uuid.UUID) -> bool:
        return await self._storage.delete(id)

    async def search(
        self,
        *,
        filters: dict | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[KnowledgeItem], int]:
        return await self._storage.search(filters=filters, offset=offset, limit=limit)

    async def create_version(
        self,
        knowledge_item_id: uuid.UUID,
        version_number: int,
        snapshot: dict,
        change_summary: str | None = None,
    ):
        return await self._storage.create_version(
            knowledge_item_id=knowledge_item_id,
            version_number=version_number,
            snapshot=snapshot,
            change_summary=change_summary,
        )

    async def get_version_history(
        self,
        knowledge_item_id: uuid.UUID,
    ):
        return await self._storage.get_version_history(
            knowledge_item_id=knowledge_item_id,
        )

    async def get_version(
        self,
        knowledge_item_id: uuid.UUID,
        version_number: int,
    ):
        return await self._storage.get_version(
            knowledge_item_id=knowledge_item_id,
            version_number=version_number,
        )

    async def get_latest_version_number(
        self,
        knowledge_item_id: uuid.UUID,
    ) -> int:
        return await self._storage.get_latest_version_number(
            knowledge_item_id=knowledge_item_id,
        )
