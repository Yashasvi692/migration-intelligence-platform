from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from migration_intelligence.models.reporting import (
    Report,
    ReportSection,
    ReportStatus,
    ReportTemplate,
)
from migration_intelligence.schemas.reporting import (
    ReportCreate,
    ReportTemplateCreate,
    ReportUpdate,
)


class ReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ReportCreate) -> Report:
        report = Report(
            project_id=data.project_id,
            report_type=data.report_type,
            title=data.title,
            intended_audience=data.intended_audience,
            scope=data.scope,
        )
        self.session.add(report)
        await self.session.flush()

        if data.sections:
            for sec_data in data.sections:
                section = ReportSection(
                    report_id=report.id,
                    section_type=sec_data.section_type,
                    title=sec_data.title,
                    content=sec_data.content,
                    sort_order=sec_data.sort_order,
                )
                self.session.add(section)

        await self.session.commit()
        saved = await self.get_by_id(report.id)
        if saved is None:
            raise RuntimeError("Failed to reload saved report")
        return saved

    async def get_by_id(self, report_id: uuid.UUID) -> Report | None:
        stmt = (
            select(Report)
            .options(selectinload(Report.sections))
            .where(Report.id == report_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_project(
        self, project_id: uuid.UUID, offset: int = 0, limit: int = 100
    ) -> list[Report]:
        stmt = (
            select(Report)
            .options(selectinload(Report.sections))
            .where(Report.project_id == project_id)
            .order_by(Report.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_project(self, project_id: uuid.UUID) -> int:
        stmt = select(Report).where(Report.project_id == project_id)
        result = await self.session.execute(stmt)
        return len(list(result.scalars().all()))

    async def update(self, report_id: uuid.UUID, data: ReportUpdate) -> Report | None:
        report = await self.get_by_id(report_id)
        if report is None:
            return None

        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return report

        stmt = update(Report).where(Report.id == report_id).values(**update_data)
        await self.session.execute(stmt)
        await self.session.commit()
        return await self.get_by_id(report_id)

    async def delete(self, report_id: uuid.UUID) -> bool:
        report = await self.get_by_id(report_id)
        if report is None:
            return False
        await self.session.delete(report)
        await self.session.commit()
        return True

    async def publish(self, report_id: uuid.UUID) -> Report | None:
        report = await self.get_by_id(report_id)
        if report is None:
            return None
        report.status = ReportStatus.PUBLISHED
        report.published_at = datetime.now(timezone.utc)
        await self.session.commit()
        return await self.get_by_id(report_id)

    async def search(
        self,
        query: str,
        project_id: uuid.UUID | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[Report]:
        stmt = (
            select(Report)
            .options(selectinload(Report.sections))
            .where(Report.title.ilike(f"%{query}%"))
        )
        if project_id:
            stmt = stmt.where(Report.project_id == project_id)
        stmt = stmt.order_by(Report.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_search(
        self, query: str, project_id: uuid.UUID | None = None
    ) -> int:
        stmt = select(Report).where(Report.title.ilike(f"%{query}%"))
        if project_id:
            stmt = stmt.where(Report.project_id == project_id)
        result = await self.session.execute(stmt)
        return len(list(result.scalars().all()))


class ReportTemplateRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ReportTemplateCreate) -> ReportTemplate:
        template = ReportTemplate(
            name=data.name,
            report_type=data.report_type,
            intended_audience=data.intended_audience,
            description=data.description,
            section_definitions=data.section_definitions,
            default_metadata=data.default_metadata,
        )
        self.session.add(template)
        await self.session.commit()
        await self.session.refresh(template)
        return template

    async def get_by_id(self, template_id: uuid.UUID) -> ReportTemplate | None:
        return await self.session.get(ReportTemplate, template_id)

    async def list_all(self) -> list[ReportTemplate]:
        stmt = select(ReportTemplate).order_by(ReportTemplate.name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_type(self, report_type: str) -> list[ReportTemplate]:
        stmt = (
            select(ReportTemplate)
            .where(ReportTemplate.report_type == report_type)
            .order_by(ReportTemplate.name)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def delete(self, template_id: uuid.UUID) -> bool:
        template = await self.get_by_id(template_id)
        if template is None:
            return False
        await self.session.delete(template)
        await self.session.commit()
        return True
