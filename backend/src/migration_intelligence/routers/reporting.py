from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.repositories.reporting import (
    ReportRepository,
    ReportTemplateRepository,
)
from migration_intelligence.schemas.common import (
    ErrorDetail,
    ListResponse,
    PaginationInfo,
    StandardResponse,
)
from migration_intelligence.schemas.reporting import (
    ReportCreate,
    ReportExportRequest,
    ReportExportResponse,
    ReportPublishRequest,
    ReportResponse,
    ReportTemplateCreate,
    ReportTemplateResponse,
    ReportUpdate,
    ScheduleCreate,
    ScheduleResponse,
    ShareLinkCreate,
    ShareLinkResponse,
)
from migration_intelligence.services.auth import User, get_current_user
from migration_intelligence.services.reporting import (
    build_report_from_template,
    create_schedule,
    create_share_link,
    delete_schedule,
    export_report,
    generate_executive_summary,
    get_share_link_by_token,
    list_schedules,
    publish_report,
    revoke_share_link,
    validate_report,
    validate_report_quality,
)

router = APIRouter(prefix="/api/v1", tags=["Reporting"])


@router.post(
    "/projects/{project_id}/reports",
    response_model=StandardResponse[ReportResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_report(
    project_id: uuid.UUID,
    data: ReportCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ReportRepository(db)
    data.project_id = project_id
    report = await repo.create(data)
    return StandardResponse[ReportResponse](
        data=ReportResponse.model_validate(report),
    )


@router.get(
    "/projects/{project_id}/reports",
    response_model=StandardResponse[ListResponse[ReportResponse]],
)
async def list_reports(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = ReportRepository(db)
    reports = await repo.get_by_project(project_id, offset=offset, limit=limit)
    total = await repo.count_by_project(project_id)
    return StandardResponse[ListResponse[ReportResponse]](
        data=ListResponse(
            items=[ReportResponse.model_validate(r) for r in reports],
            total=total,
            offset=offset,
            limit=limit,
        ),
        pagination=PaginationInfo(offset=offset, limit=limit, total=total),
    )


@router.get(
    "/reports/search",
    response_model=StandardResponse[ListResponse[ReportResponse]],
)
async def search_reports(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str = Query(..., min_length=1),
    project_id: uuid.UUID | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    repo = ReportRepository(db)
    reports = await repo.search(q, project_id=project_id, offset=offset, limit=limit)
    total = await repo.count_search(q, project_id=project_id)
    return StandardResponse[ListResponse[ReportResponse]](
        data=ListResponse(
            items=[ReportResponse.model_validate(r) for r in reports],
            total=total,
            offset=offset,
            limit=limit,
        ),
        pagination=PaginationInfo(offset=offset, limit=limit, total=total),
    )


@router.get(
    "/reports/{report_id}",
    response_model=StandardResponse[ReportResponse],
)
async def get_report(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = ReportRepository(db)
    report = await repo.get_by_id(report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[ReportResponse](
        data=ReportResponse.model_validate(report),
    )


@router.patch(
    "/reports/{report_id}",
    response_model=StandardResponse[ReportResponse],
)
async def update_report(
    report_id: uuid.UUID,
    data: ReportUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = ReportRepository(db)
    report = await repo.update(report_id, data)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[ReportResponse](
        data=ReportResponse.model_validate(report),
    )


@router.delete(
    "/reports/{report_id}",
    response_model=StandardResponse[None],
)
async def delete_report(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = ReportRepository(db)
    deleted = await repo.delete(report_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[None]()


@router.post(
    "/reports/{report_id}/publish",
    response_model=StandardResponse[ReportResponse],
)
async def publish_report_endpoint(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _body: ReportPublishRequest | None = None,
):
    report = await publish_report(db, report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[ReportResponse](
        data=ReportResponse.model_validate(report),
    )


@router.post(
    "/reports/{report_id}/validate",
    response_model=StandardResponse[dict],
)
async def validate_report_endpoint(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await validate_report(db, report_id)
    if not result.get("valid") and any(result.get("errors", [])):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorDetail(
                code="VALIDATION_ERROR",
                message="Report validation failed",
                details=result,
            ).model_dump(),
        )
    return StandardResponse[dict](data=result)


@router.post(
    "/reports/{report_id}/generate-summary",
    response_model=StandardResponse[ReportResponse],
)
async def generate_summary_endpoint(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    report = await generate_executive_summary(db, report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[ReportResponse](
        data=ReportResponse.model_validate(report),
    )


# --- Report Template Endpoints ---


@router.post(
    "/report-templates",
    response_model=StandardResponse[ReportTemplateResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_template(
    data: ReportTemplateCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = ReportTemplateRepository(db)
    template = await repo.create(data)
    return StandardResponse[ReportTemplateResponse](
        data=ReportTemplateResponse.model_validate(template),
    )


@router.get(
    "/report-templates",
    response_model=StandardResponse[ListResponse[ReportTemplateResponse]],
)
async def list_templates(
    db: Annotated[AsyncSession, Depends(get_db)],
    report_type: str | None = Query(None),
):
    repo = ReportTemplateRepository(db)
    if report_type:
        templates = await repo.get_by_type(report_type)
    else:
        templates = await repo.list_all()
    return StandardResponse[ListResponse[ReportTemplateResponse]](
        data=ListResponse(
            items=[ReportTemplateResponse.model_validate(t) for t in templates],
            total=len(templates),
            offset=0,
            limit=len(templates) if templates else 1,
        ),
    )


@router.get(
    "/report-templates/{template_id}",
    response_model=StandardResponse[ReportTemplateResponse],
)
async def get_template(
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = ReportTemplateRepository(db)
    template = await repo.get_by_id(template_id)
    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report template not found"
            ).model_dump(),
        )
    return StandardResponse[ReportTemplateResponse](
        data=ReportTemplateResponse.model_validate(template),
    )


@router.post(
    "/projects/{project_id}/reports/from-template/{template_id}",
    response_model=StandardResponse[ReportResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_report_from_template(
    project_id: uuid.UUID,
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    title: str = Query(..., min_length=1),
    intended_audience: str | None = Query(None),
):
    report = await build_report_from_template(
        db,
        project_id=project_id,
        template_id=template_id,
        title=title,
        intended_audience=intended_audience,
    )
    return StandardResponse[ReportResponse](
        data=ReportResponse.model_validate(report),
    )


# --- Export Endpoints ---


@router.post(
    "/reports/{report_id}/export",
    response_model=StandardResponse[ReportExportResponse],
)
async def export_report_endpoint(
    report_id: uuid.UUID,
    body: ReportExportRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await export_report(db, report_id, body.format)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[ReportExportResponse](data=result)


# --- Share Link Endpoints ---


@router.post(
    "/share-links",
    response_model=StandardResponse[ShareLinkResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_share_link_endpoint(
    data: ShareLinkCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    link = await create_share_link(db, data)
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[ShareLinkResponse](
        data=ShareLinkResponse.model_validate(link),
    )


@router.get(
    "/share-links/{token}",
    response_model=StandardResponse[ShareLinkResponse],
)
async def get_share_link_endpoint(
    token: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    link = await get_share_link_by_token(db, token)
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Share link not found"
            ).model_dump(),
        )
    return StandardResponse[ShareLinkResponse](
        data=ShareLinkResponse.model_validate(link),
    )


@router.delete(
    "/share-links/{link_id}",
    response_model=StandardResponse[None],
)
async def revoke_share_link_endpoint(
    link_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    deleted = await revoke_share_link(db, link_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Share link not found"
            ).model_dump(),
        )
    return StandardResponse[None]()


# --- Schedule Endpoints ---


@router.post(
    "/report-schedules",
    response_model=StandardResponse[ScheduleResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_schedule_endpoint(
    data: ScheduleCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    schedule = await create_schedule(db, data)
    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[ScheduleResponse](
        data=ScheduleResponse.model_validate(schedule),
    )


@router.get(
    "/report-schedules",
    response_model=StandardResponse[ListResponse[ScheduleResponse]],
)
async def list_schedules_endpoint(
    db: Annotated[AsyncSession, Depends(get_db)],
    report_id: uuid.UUID | None = Query(None),
):
    schedules = await list_schedules(db, report_id=report_id)
    return StandardResponse[ListResponse[ScheduleResponse]](
        data=ListResponse(
            items=[ScheduleResponse.model_validate(s) for s in schedules],
            total=len(schedules),
            offset=0,
            limit=len(schedules) if schedules else 1,
        ),
    )


@router.delete(
    "/report-schedules/{schedule_id}",
    response_model=StandardResponse[None],
)
async def delete_schedule_endpoint(
    schedule_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    deleted = await delete_schedule(db, schedule_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Schedule not found"
            ).model_dump(),
        )
    return StandardResponse[None]()


# --- Quality Validation Endpoint ---


@router.post(
    "/reports/{report_id}/quality",
    response_model=StandardResponse[dict],
)
async def validate_quality_endpoint(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await validate_report_quality(db, report_id)
    if result.get("errors") and "Report not found" in result["errors"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Report not found"
            ).model_dump(),
        )
    return StandardResponse[dict](data=result)
