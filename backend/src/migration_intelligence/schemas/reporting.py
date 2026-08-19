from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field

from migration_intelligence.models.reporting import (
    ReportStatus,
    ReportType,
    SectionType,
)


class ReportSectionCreate(BaseModel):
    section_type: SectionType
    title: str = Field(..., max_length=500)
    content: dict | None = None
    sort_order: int = 0


class ReportSectionResponse(BaseModel):
    id: uuid.UUID
    report_id: uuid.UUID
    section_type: SectionType
    title: str
    content: dict | None
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportCreate(BaseModel):
    project_id: uuid.UUID
    report_type: ReportType
    title: str = Field(..., max_length=500)
    intended_audience: str | None = Field(None, max_length=255)
    scope: str | None = None
    sections: list[ReportSectionCreate] | None = None


class ReportUpdate(BaseModel):
    title: Annotated[str | None, Field(max_length=500)] = None
    status: ReportStatus | None = None
    intended_audience: Annotated[str | None, Field(max_length=255)] = None
    scope: str | None = None
    executive_summary: str | None = None
    findings: dict | None = None
    recommendations: dict | None = None
    report_metadata: dict | None = None


class ReportResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    report_type: ReportType
    title: str
    status: ReportStatus
    version: int
    intended_audience: str | None
    scope: str | None
    executive_summary: str | None
    findings: dict | None
    recommendations: dict | None
    report_metadata: dict | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    sections: list[ReportSectionResponse] | None = None

    model_config = {"from_attributes": True}


class ReportTemplateCreate(BaseModel):
    name: str = Field(..., max_length=255)
    report_type: ReportType
    intended_audience: str | None = Field(None, max_length=255)
    description: str | None = None
    section_definitions: dict | None = None
    default_metadata: dict | None = None


class ReportTemplateResponse(BaseModel):
    id: uuid.UUID
    name: str
    report_type: ReportType
    intended_audience: str | None
    description: str | None
    section_definitions: dict | None
    default_metadata: dict | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ReportPublishRequest(BaseModel):
    notes: str | None = None


class ReportExportRequest(BaseModel):
    format: str = Field(..., pattern="^(json|html|txt|pdf|docx)$")


class ReportExportResponse(BaseModel):
    report_id: uuid.UUID
    format: str
    content: str
    filename: str
    mime_type: str


class ShareLinkCreate(BaseModel):
    report_id: uuid.UUID
    expires_in_days: int = 7
    permission: str = "view"


class ShareLinkResponse(BaseModel):
    id: uuid.UUID
    report_id: uuid.UUID
    token: str
    expires_at: datetime
    permission: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ScheduleCreate(BaseModel):
    report_id: uuid.UUID
    cron_expression: str = Field(..., pattern=r"^(\S+\s+){4}\S+$")
    recipients: list[str] | None = None


class ScheduleResponse(BaseModel):
    id: uuid.UUID
    report_id: uuid.UUID
    cron_expression: str
    recipients: list[str] | None
    active: bool
    created_at: datetime
    last_run_at: datetime | None

    model_config = {"from_attributes": True}


class ValidationResult(BaseModel):
    valid: bool
    errors: list[str]
    warnings: list[str]
    section_count: int = 0
    formatting: dict | None = None
    citations: dict | None = None
    export: dict | None = None
    accessibility: dict | None = None
