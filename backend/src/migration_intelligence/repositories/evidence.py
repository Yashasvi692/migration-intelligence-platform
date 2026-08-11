import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.evidence import EvidenceRecord
from migration_intelligence.schemas.evidence import (
    EvidenceRecordCreate,
    EvidenceRecordUpdate,
)


class EvidenceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: EvidenceRecordCreate) -> EvidenceRecord:
        record = EvidenceRecord(**data.model_dump())
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def get(self, id: uuid.UUID) -> EvidenceRecord | None:
        return await self.session.get(EvidenceRecord, id)

    async def update(
        self, id: uuid.UUID, data: EvidenceRecordUpdate
    ) -> EvidenceRecord | None:
        record = await self.session.get(EvidenceRecord, id)
        if record is None:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(record, key, value)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def delete(self, id: uuid.UUID) -> bool:
        record = await self.session.get(EvidenceRecord, id)
        if record is None:
            return False
        await self.session.delete(record)
        await self.session.commit()
        return True

    async def search(
        self,
        *,
        filters: dict | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[EvidenceRecord], int]:
        query = select(EvidenceRecord)
        count_query = select(func.count()).select_from(EvidenceRecord)

        if filters:
            for field, value in filters.items():
                if hasattr(EvidenceRecord, field) and value is not None:
                    column = getattr(EvidenceRecord, field)
                    query = query.where(column == value)
                    count_query = count_query.where(column == value)

        total = await self.session.scalar(count_query)
        if total is None:
            total = 0

        result = await self.session.execute(query.offset(offset).limit(limit))
        records = list(result.scalars().all())

        return records, total
