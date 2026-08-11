from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.schemas.common import ErrorDetail, StandardResponse
from migration_intelligence.services.analysis_orchestrator import run_analysis
from migration_intelligence.services.auth import User, get_current_user

router = APIRouter(prefix="/api/v1/projects/{project_id}/analyze", tags=["Analysis"])


@router.post(
    "",
    response_model=StandardResponse[dict],
    status_code=status.HTTP_200_OK,
)
async def analyze_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    try:
        result = await run_analysis(db, project_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorDetail(
                code="ANALYSIS_FAILED",
                message=f"Analysis failed: {str(e)}",
            ).model_dump(),
        )

    return StandardResponse[dict](
        data={
            "project": result.project.model_dump(),
            "context_id": str(result.context_id) if result.context_id else None,
            "knowledge_items_created": result.knowledge_items_created,
            "relationships_created": result.relationships_created,
            "rerun": result.rerun,
            "intelligence_summary": {
                "findings_count": len(result.intelligence.findings),
                "insights_count": len(result.intelligence.insights),
                "recommendations_count": len(result.intelligence.recommendations),
                "risk_assessments_count": len(result.intelligence.risk_assessments),
                "alternatives_count": len(result.intelligence.alternatives),
                "confidence": result.intelligence.confidence_breakdown.overall
                if result.intelligence.confidence_breakdown
                else "unknown",
            },
        },
    )
