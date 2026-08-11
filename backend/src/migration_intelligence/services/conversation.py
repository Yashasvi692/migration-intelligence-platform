from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class ConversationTurn:
    role: str
    content: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    citations: list[dict] = field(default_factory=list)


@dataclass
class ConversationSession:
    session_id: str
    project_id: str | None = None
    intelligence_id: str | None = None
    persona_id: str = "general"
    turns: list[ConversationTurn] = field(default_factory=list)
    context: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ConversationManager:
    def __init__(self):
        self._sessions: dict[str, ConversationSession] = {}

    def create_session(
        self,
        project_id: str | None = None,
        intelligence_id: str | None = None,
        persona_id: str = "general",
    ) -> ConversationSession:
        session = ConversationSession(
            session_id=str(uuid.uuid4()),
            project_id=project_id,
            intelligence_id=intelligence_id,
            persona_id=persona_id,
        )
        self._sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> ConversationSession | None:
        return self._sessions.get(session_id)

    def add_turn(
        self,
        session_id: str,
        role: str,
        content: str,
        citations: list[dict] | None = None,
    ) -> ConversationTurn | None:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        turn = ConversationTurn(
            role=role,
            content=content,
            citations=citations or [],
        )
        session.turns.append(turn)
        session.updated_at = datetime.now(timezone.utc)
        return turn

    def get_history(self, session_id: str) -> list[ConversationTurn]:
        session = self._sessions.get(session_id)
        return session.turns if session else []

    def get_context_summary(self, session_id: str) -> dict:
        session = self._sessions.get(session_id)
        if session is None:
            return {}
        return {
            "session_id": session.session_id,
            "project_id": session.project_id,
            "intelligence_id": session.intelligence_id,
            "persona_id": session.persona_id,
            "turn_count": len(session.turns),
            "last_updated": session.updated_at.isoformat(),
        }

    def update_context(self, session_id: str, updates: dict) -> bool:
        session = self._sessions.get(session_id)
        if session is None:
            return False
        session.context.update(updates)
        session.updated_at = datetime.now(timezone.utc)
        return True


class FollowUpHandler:
    def __init__(self, conversation_manager: ConversationManager):
        self.conversation_manager = conversation_manager

    def build_context_for_follow_up(self, session_id: str) -> str:
        history = self.conversation_manager.get_history(session_id)
        if not history:
            return ""

        context_parts = ["Previous conversation:"]
        for turn in history[-6:]:
            prefix = "User: " if turn.role == "user" else "Assistant: "
            context_parts.append(f"{prefix}{turn.content[:500]}")
        return "\n".join(context_parts)


class CitationSupport:
    @staticmethod
    def format_citation(source_id: str, title: str, relevance: float = 0.0) -> dict:
        return {
            "source_id": source_id,
            "title": title,
            "relevance_score": round(relevance, 2),
        }

    @staticmethod
    def build_citation_block(citations: list[dict]) -> str:
        if not citations:
            return ""
        lines = ["\n**Sources:**"]
        for i, c in enumerate(citations, 1):
            title = c.get("title", "Unknown")
            lines.append(f"  [{i}] {title}")
        return "\n".join(lines)

    @staticmethod
    def attach_citations(
        turn: ConversationTurn, evidence_items: list
    ) -> ConversationTurn:
        for item in evidence_items or []:
            title = getattr(item, "title", "Unknown")
            turn.citations.append(
                CitationSupport.format_citation(
                    source_id=str(getattr(item, "knowledge_item_id", "")),
                    title=title,
                    relevance=getattr(item, "relevance_score", 0.0),
                )
            )
        return turn
