from __future__ import annotations

import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.models.intelligence import MigrationConfidenceLevel
from migration_intelligence.repositories.migration import MigrationRepository
from migration_intelligence.schemas.common import (
    ErrorDetail,
    ListResponse,
    PaginationInfo,
    StandardResponse,
)
from migration_intelligence.schemas.intelligence import (
    MigrationIntelligenceCreate,
    MigrationIntelligenceResponse,
)
from migration_intelligence.schemas.migration_engine import MigrationIntelligenceResult
from migration_intelligence.schemas.persona_registry import PersonaAdaptationResult
from migration_intelligence.schemas.retrieval import RetrievalRequest
from migration_intelligence.services.auth import User, get_current_user
from migration_intelligence.services.migration_engine import (
    execute_migration_intelligence,
)
from migration_intelligence.services.persona_adaptation import (
    PersonaIntelligenceGenerator,
)

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/intelligence", tags=["Intelligence"]
)

_persona_generator = PersonaIntelligenceGenerator()


@router.post(
    "/generate",
    response_model=StandardResponse[MigrationIntelligenceResponse],
    status_code=status.HTTP_201_CREATED,
)
async def generate_intelligence(
    project_id: uuid.UUID,
    request: RetrievalRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    request.project_id = project_id
    result = await execute_migration_intelligence(db, request)

    repo = MigrationRepository(db)
    create_data = MigrationIntelligenceCreate(
        project_id=project_id,
        decision_context=result.retrieval_context.model_dump_json()
        if result.retrieval_context
        else None,
        findings=json.dumps([f.model_dump() for f in result.findings]),
        insights=json.dumps([i.model_dump() for i in result.insights]),
        compatibility_analysis=result.compatibility.model_dump_json()
        if result.compatibility
        else None,
        risk_assessment=json.dumps([r.model_dump() for r in result.risk_assessments]),
        alternative_analysis=json.dumps([a.model_dump() for a in result.alternatives]),
        recommendations=json.dumps([r.model_dump() for r in result.recommendations]),
        confidence_level=MigrationConfidenceLevel(result.confidence_breakdown.overall)
        if result.confidence_breakdown
        else None,
        supporting_evidence=result.evidence_package.model_dump_json()
        if result.evidence_package
        else None,
        intelligence_metadata=json.dumps(result.intelligence_metadata),
    )
    intelligence = await repo.create(create_data)
    return StandardResponse[MigrationIntelligenceResponse](
        data=MigrationIntelligenceResponse.model_validate(intelligence),
    )


@router.get(
    "",
    response_model=StandardResponse[ListResponse[MigrationIntelligenceResponse]],
)
async def list_intelligence(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = MigrationRepository(db)
    items, total = await repo.search(
        filters={"project_id": project_id},
        offset=offset,
        limit=limit,
    )
    return StandardResponse[ListResponse[MigrationIntelligenceResponse]](
        data=ListResponse(
            items=[MigrationIntelligenceResponse.model_validate(i) for i in items],
            total=total,
            offset=offset,
            limit=limit,
        ),
        pagination=PaginationInfo(offset=offset, limit=limit, total=total),
    )


@router.get(
    "/latest",
    response_model=StandardResponse[MigrationIntelligenceResponse],
)
async def get_latest_intelligence(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = MigrationRepository(db)
    items, _ = await repo.search(
        filters={"project_id": project_id},
        offset=0,
        limit=1,
    )
    if not items:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND",
                message="No intelligence found for this project",
            ).model_dump(),
        )
    return StandardResponse[MigrationIntelligenceResponse](
        data=MigrationIntelligenceResponse.model_validate(items[0]),
    )


@router.get(
    "/{intelligence_id}",
    response_model=StandardResponse[MigrationIntelligenceResponse],
)
async def get_intelligence(
    project_id: uuid.UUID,
    intelligence_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = MigrationRepository(db)
    item = await repo.get(intelligence_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Intelligence not found"
            ).model_dump(),
        )
    return StandardResponse[MigrationIntelligenceResponse](
        data=MigrationIntelligenceResponse.model_validate(item),
    )


@router.post(
    "/{intelligence_id}/persona",
    response_model=StandardResponse[PersonaAdaptationResult],
)
async def adapt_intelligence_for_persona(
    project_id: uuid.UUID,
    intelligence_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    persona_id: str = Query(...),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    repo = MigrationRepository(db)
    item = await repo.get(intelligence_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND", message="Intelligence not found"
            ).model_dump(),
        )

    findings = json.loads(item.findings) if item.findings else []
    insights = json.loads(item.insights) if item.insights else []
    risk_assessments = json.loads(item.risk_assessment) if item.risk_assessment else []
    alternatives = (
        json.loads(item.alternative_analysis) if item.alternative_analysis else []
    )
    recommendations_data = (
        json.loads(item.recommendations) if item.recommendations else []
    )

    from migration_intelligence.schemas.migration_engine import (
        Finding,
        Insight,
        MigrationAlternative,
        Recommendation,
        RiskAssessment,
    )

    result = MigrationIntelligenceResult(
        project_id=project_id,
        findings=[Finding(**f) for f in findings],
        insights=[Insight(**i) for i in insights],
        risk_assessments=[RiskAssessment(**r) for r in risk_assessments],
        alternatives=[MigrationAlternative(**a) for a in alternatives],
        recommendations=[Recommendation(**r) for r in recommendations_data],
    )

    adapted = await _persona_generator.generate(result, persona_id)
    return StandardResponse[PersonaAdaptationResult](data=adapted)
