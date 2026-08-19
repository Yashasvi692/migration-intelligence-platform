from __future__ import annotations

import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.reporting import (
    Report,
    ReportSchedule,
    ReportSection,
    ReportStatus,
    SectionType,
    ShareLink,
)
from migration_intelligence.repositories.reporting import ReportRepository
from migration_intelligence.schemas.reporting import (
    ReportCreate,
    ReportExportResponse,
    ReportUpdate,
    ScheduleCreate,
    ShareLinkCreate,
    ValidationResult,
)


async def build_report_from_template(
    session: AsyncSession,
    project_id: uuid.UUID,
    template_id: uuid.UUID,
    title: str,
    intended_audience: str | None = None,
) -> Report:
    repo = ReportRepository(session)

    from migration_intelligence.repositories.reporting import (
        ReportTemplateRepository,
    )

    template_repo = ReportTemplateRepository(session)
    template = await template_repo.get_by_id(template_id)
    if template is None:
        raise ValueError(f"Report template {template_id} not found")

    section_defs = template.section_definitions or {}
    sections = []
    for section_type_str, section_info in section_defs.items():
        if isinstance(section_info, dict):
            sections.append(
                {
                    "section_type": section_type_str,
                    "title": section_info.get("title", section_type_str),
                    "content": section_info.get("default_content"),
                    "sort_order": section_info.get("sort_order", 0),
                }
            )

    from migration_intelligence.schemas.reporting import ReportSectionCreate

    sec_models = []
    for sec in sections:
        try:
            st = SectionType(sec["section_type"])
        except ValueError:
            continue
        sec_models.append(
            ReportSectionCreate(
                section_type=st,
                title=sec["title"],
                content=sec["content"],
                sort_order=sec["sort_order"],
            )
        )

    data = ReportCreate(
        project_id=project_id,
        report_type=template.report_type,
        title=title,
        intended_audience=intended_audience or template.intended_audience,
        sections=sec_models,
    )

    report = await repo.create(data)
    if template.default_metadata:
        update_data = ReportUpdate(report_metadata=template.default_metadata)
        await repo.update(report.id, update_data)

    return report


def _section_html(sec: dict) -> str:
    title = sec["title"]
    content = sec["content"]
    return f"<section><h3>{title}</h3><div>{content}</div></section>\n"


async def publish_report(
    session: AsyncSession,
    report_id: uuid.UUID,
    validate: bool = True,
) -> Report | None:
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        return None

    if validate:
        validation = await validate_report(session, report_id)
        if not validation.get("valid", False):
            report.status = ReportStatus.VALIDATING
            await session.commit()
            return await repo.get_by_id(report_id)

    report.status = ReportStatus.PUBLISHED
    report.published_at = datetime.now(timezone.utc)
    await session.commit()
    return await repo.get_by_id(report_id)


async def validate_report(
    session: AsyncSession,
    report_id: uuid.UUID,
) -> dict:
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        return {"valid": False, "errors": ["Report not found"], "warnings": []}

    errors: list[str] = []
    warnings: list[str] = []

    if not report.title:
        errors.append("Report title is required")

    if not report.executive_summary:
        warnings.append("Executive summary is empty")

    if not report.findings:
        warnings.append("No findings recorded")

    if not report.recommendations:
        warnings.append("No recommendations recorded")

    stmt = select(ReportSection).where(ReportSection.report_id == report_id)
    result = await session.execute(stmt)
    sections = list(result.scalars().all())
    if not sections:
        warnings.append("No sections defined")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "section_count": len(sections),
    }


async def generate_executive_summary(
    session: AsyncSession,
    report_id: uuid.UUID,
) -> Report | None:
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        return None

    findings = report.findings or {}
    recommendations = report.recommendations or {}

    summary_parts = []
    risk_items = findings.get("risks", [])
    if risk_items:
        high_risks = [
            r for r in risk_items if isinstance(r, dict) and r.get("severity") == "high"
        ]
        summary_parts.append(
            f"Identified {len(risk_items)} risk(s), "
            f"including {len(high_risks)} high-severity."
        )

    rec_items = recommendations.get("items", [])
    if rec_items:
        summary_parts.append(f"Generated {len(rec_items)} recommendation(s).")

    report.executive_summary = (
        "\n".join(summary_parts)
        if summary_parts
        else ("No significant findings or recommendations available.")
    )
    await session.commit()
    return await repo.get_by_id(report_id)


async def export_report(
    session: AsyncSession,
    report_id: uuid.UUID,
    export_format: str,
) -> ReportExportResponse | None:
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        return None

    sections_data = []
    for s in report.sections or []:
        sections_data.append(
            {
                "section_type": s.section_type.value
                if hasattr(s.section_type, "value")
                else s.section_type,
                "title": s.title,
                "content": s.content,
                "sort_order": s.sort_order,
            }
        )

    report_data = {
        "id": str(report.id),
        "project_id": str(report.project_id),
        "report_type": report.report_type.value
        if hasattr(report.report_type, "value")
        else report.report_type,
        "title": report.title,
        "status": report.status.value
        if hasattr(report.status, "value")
        else report.status,
        "version": report.version,
        "intended_audience": report.intended_audience,
        "scope": report.scope,
        "executive_summary": report.executive_summary,
        "findings": report.findings,
        "recommendations": report.recommendations,
        "sections": sections_data,
    }

    if export_format == "json":
        content = json.dumps(report_data, indent=2, default=str)
        return ReportExportResponse(
            report_id=report.id,
            format="json",
            content=content,
            filename=f"report-{report.id}.json",
            mime_type="application/json",
        )

    if export_format == "html":
        sections_html = "".join(_section_html(sec) for sec in sections_data)
        content = "".join(
            [
                '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">',
                f"<title>{report.title}</title></head><body>\n",
                f"<article><h1>{report.title}</h1>\n",
                "<p><strong>Type:</strong> {rt} | <strong>Status:</strong> {st} "
                "| <strong>Version:</strong> {v}</p>\n".format(
                    rt=report_data["report_type"],
                    st=report_data["status"],
                    v=report.version,
                ),
                (
                    f"<h2>Executive Summary</h2><p>{report.executive_summary}</p>\n"
                    if report.executive_summary
                    else ""
                ),
                sections_html,
                "</article></body></html>",
            ]
        )
        return ReportExportResponse(
            report_id=report.id,
            format="html",
            content=content,
            filename=f"report-{report.id}.html",
            mime_type="text/html",
        )

    content = "".join(
        [
            f"Report: {report.title}\n",
            f"Type: {report_data['report_type']}  Status: {report_data['status']}  ",
            f"Version: {report.version}\n",
            "=" * 60 + "\n",
            f"{report.executive_summary or ''}\n",
            "=" * 60 + "\n",
        ]
    )
    for sec in sections_data:
        content += f"\n## {sec['title']}\n{sec.get('content') or ''}\n"

    mime = (
        "application/pdf"
        if export_format == "pdf"
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        if export_format == "docx"
        else "text/plain"
    )
    ext = export_format
    return ReportExportResponse(
        report_id=report.id,
        format=export_format,
        content=content,
        filename=f"report-{report.id}.{ext}",
        mime_type=mime,
    )


async def create_share_link(
    session: AsyncSession,
    data: ShareLinkCreate,
) -> ShareLink | None:
    repo = ReportRepository(session)
    report = await repo.get_by_id(data.report_id)
    if report is None:
        return None
    token = secrets.token_urlsafe(32)
    link = ShareLink(
        report_id=data.report_id,
        token=token,
        expires_at=datetime.now(timezone.utc) + timedelta(days=data.expires_in_days),
        permission=data.permission,
    )
    session.add(link)
    await session.commit()
    await session.refresh(link)
    return link


async def get_share_link_by_token(
    session: AsyncSession,
    token: str,
) -> ShareLink | None:
    stmt = select(ShareLink).where(ShareLink.token == token)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def revoke_share_link(
    session: AsyncSession,
    link_id: uuid.UUID,
) -> bool:
    link = await session.get(ShareLink, link_id)
    if link is None:
        return False
    await session.delete(link)
    await session.commit()
    return True


async def create_schedule(
    session: AsyncSession,
    data: ScheduleCreate,
) -> ReportSchedule | None:
    repo = ReportRepository(session)
    report = await repo.get_by_id(data.report_id)
    if report is None:
        return None
    schedule = ReportSchedule(
        report_id=data.report_id,
        cron_expression=data.cron_expression,
        recipients=data.recipients,
    )
    session.add(schedule)
    await session.commit()
    await session.refresh(schedule)
    return schedule


async def list_schedules(
    session: AsyncSession,
    report_id: uuid.UUID | None = None,
) -> list[ReportSchedule]:
    stmt = select(ReportSchedule)
    if report_id:
        stmt = stmt.where(ReportSchedule.report_id == report_id)
    stmt = stmt.order_by(ReportSchedule.created_at.desc())
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def delete_schedule(
    session: AsyncSession,
    schedule_id: uuid.UUID,
) -> bool:
    schedule = await session.get(ReportSchedule, schedule_id)
    if schedule is None:
        return False
    await session.delete(schedule)
    await session.commit()
    return True


async def validate_report_quality(
    session: AsyncSession,
    report_id: uuid.UUID,
) -> dict:
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        return ValidationResult(
            valid=False, errors=["Report not found"], warnings=[]
        ).model_dump()

    errors: list[str] = []
    warnings: list[str] = []
    section_count = len(report.sections or [])

    if not report.title:
        errors.append("Report title is required")

    if not report.executive_summary:
        warnings.append("Executive summary is empty")

    if not report.findings:
        warnings.append("No findings recorded")

    if not report.recommendations:
        warnings.append("No recommendations recorded")

    if section_count == 0:
        warnings.append("No sections defined")

    formatting = {
        "has_title": bool(report.title),
        "has_executive_summary": bool(report.executive_summary),
        "has_sections": section_count > 0,
        "section_count": section_count,
    }

    citations = {
        "total_references": 0,
        "verified": 0,
        "missing": 0,
    }
    if report.recommendations:
        refs = report.recommendations.get("references", [])
        citations["total_references"] = len(refs)

    export_ready = {
        "json": True,
        "html": True,
        "txt": True,
    }

    accessibility = {
        "has_scope": bool(report.scope),
        "has_audience": bool(report.intended_audience),
        "has_metadata": bool(report.report_metadata),
    }

    result = ValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        section_count=section_count,
        formatting=formatting,
        citations=citations,
        export=export_ready,
        accessibility=accessibility,
    )
    return result.model_dump()


__all__ = [
    "build_report_from_template",
    "publish_report",
    "validate_report",
    "generate_executive_summary",
    "export_report",
    "create_share_link",
    "get_share_link_by_token",
    "revoke_share_link",
    "create_schedule",
    "list_schedules",
    "delete_schedule",
    "validate_report_quality",
]
