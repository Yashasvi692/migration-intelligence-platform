from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.database import get_db
from migration_intelligence.core.logging import get_logger
from migration_intelligence.schemas.common import ErrorDetail, StandardResponse
from migration_intelligence.services.auth import User, get_current_user
from migration_intelligence.services.conversation import ConversationManager
from migration_intelligence.services.conversation_ai_service import (
    ConversationAIService,
)

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/conversations",
    tags=["AI Conversation"],
)

_manager = ConversationManager()

_USER_QUESTION_MARKER = "User question: "


def _extract_user_question(raw: str) -> str:
    if _USER_QUESTION_MARKER in raw:
        return raw.split(_USER_QUESTION_MARKER, 1)[1].strip()
    return raw.strip()


@router.post(
    "",
    response_model=StandardResponse[dict],
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    project_id: uuid.UUID,
    persona_id: str = Query("general"),
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    session = _manager.create_session(
        project_id=str(project_id),
        persona_id=persona_id,
    )
    return StandardResponse[dict](
        data={
            "session_id": session.session_id,
            "project_id": session.project_id,
            "persona_id": session.persona_id,
            "created_at": session.created_at.isoformat(),
        },
    )


@router.post(
    "/{session_id}/messages",
    response_model=StandardResponse[dict],
)
async def send_message(
    project_id: uuid.UUID,
    session_id: str,
    content: str = Query(..., min_length=1),
    db: Annotated[AsyncSession | None, Depends(get_db)] = None,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    session = _manager.get_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND",
                message="Conversation session not found",
            ).model_dump(),
        )

    user_turn = _manager.add_turn(session_id, "user", content)
    if user_turn is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND",
                message="Conversation session not found",
            ).model_dump(),
        )

    logger.info(
        "conversation.send_message: entered project_id=%s session_id=%s content_len=%d",
        project_id,
        session_id,
        len(content),
    )
    user_question = _extract_user_question(content)
    logger.info(
        "conversation.send_message: extracted_question_len=%d question=%s",
        len(user_question),
        user_question[:120],
    )
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorDetail(
                code="DB_UNAVAILABLE",
                message="Database session unavailable",
            ).model_dump(),
        )
    ai_service = ConversationAIService(db, _manager)
    ai_content, ai_citations = await ai_service.generate_response_with_citations(
        session, user_question
    )
    logger.info(
        "conversation.send_message: ai_response_len=%d ai_response=%s citations=%d",
        len(ai_content),
        ai_content[:120],
        len(ai_citations),
    )
    ai_turn = _manager.add_turn(
        session_id, "assistant", ai_content, citations=ai_citations
    )

    return StandardResponse[dict](
        data={
            "user_message": {
                "role": user_turn.role,
                "content": user_turn.content,
                "timestamp": user_turn.timestamp.isoformat(),
            },
            "assistant_message": {
                "role": ai_turn.role if ai_turn else "assistant",
                "content": ai_turn.content if ai_turn else ai_content,
                "citations": ai_turn.citations if ai_turn else [],
                "timestamp": ai_turn.timestamp.isoformat() if ai_turn else None,
            },
        },
    )


@router.get(
    "/{session_id}",
    response_model=StandardResponse[dict],
)
async def get_conversation(
    project_id: uuid.UUID,
    session_id: str,
    current_user: Annotated[User | None, Depends(get_current_user)] = None,
):
    session = _manager.get_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorDetail(
                code="NOT_FOUND",
                message="Conversation session not found",
            ).model_dump(),
        )

    return StandardResponse[dict](
        data={
            "session_id": session.session_id,
            "project_id": session.project_id,
            "persona_id": session.persona_id,
            "turns": [
                {
                    "role": t.role,
                    "content": t.content,
                    "timestamp": t.timestamp.isoformat(),
                    "citations": t.citations,
                }
                for t in session.turns
            ],
            "turn_count": len(session.turns),
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
        },
    )
