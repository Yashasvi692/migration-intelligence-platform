from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.core.logging import get_logger
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.repositories.knowledge import KnowledgeRepository
from migration_intelligence.repositories.migration import MigrationRepository
from migration_intelligence.repositories.project import ProjectRepository
from migration_intelligence.schemas.ai_capability import ProviderRequest
from migration_intelligence.services.context_assembler import (
    AssembledContext,
    ContextAssembler,
    extract_citations,
)
from migration_intelligence.services.conversation import (
    ConversationManager,
    ConversationSession,
)
from migration_intelligence.services.provider_interface import AIProvider
from migration_intelligence.services.provider_manager import ProviderFactory

logger = get_logger(__name__)

_MAX_HISTORY_TURNS = 10


class ConversationAIService:
    def __init__(
        self,
        db: AsyncSession,
        conversation_manager: ConversationManager,
    ) -> None:
        self.db = db
        self.conversation_manager = conversation_manager
        self.project_repo = ProjectRepository(db)
        self.migration_repo = MigrationRepository(db)
        self.knowledge_repo = KnowledgeRepository(db)
        self.context_repo = ContextRepository(db)
        self._provider: AIProvider | None = None

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    async def generate_response(
        self,
        session: ConversationSession,
        user_question: str,
    ) -> str:
        content, _citations = await self.generate_response_with_citations(
            session, user_question
        )
        return content

    async def generate_response_with_citations(
        self,
        session: ConversationSession,
        user_question: str,
    ) -> tuple[str, list[dict]]:
        """Generate an assistant reply and the citations it referenced.

        The response shape is intentionally decoupled from the provider so
        that streaming can later be enabled by swapping the execution step
        (``_execute``) for a streaming variant without touching message
        construction or context assembly.
        """
        logger.info(
            "conversation.generate_response: entered session_id=%s "
            "project_id=%s persona=%s",
            session.session_id,
            session.project_id,
            session.persona_id,
        )

        messages, assembler = await self._build_messages(session, user_question)
        logger.info(
            "conversation.generate_response: prompt_built "
            "system_prompt_len=%d total_messages=%d roles=%s",
            len(messages[0]["content"]) if messages else 0,
            len(messages),
            [m["role"] for m in messages],
        )

        provider = await self._get_provider()
        provider_req = ProviderRequest(
            messages=messages,
            temperature=0.7,
            max_tokens=2048,
        )
        logger.info(
            "conversation.generate_response: executing "
            "provider=%s model=%s temperature=%s max_tokens=%s "
            "request_message_count=%d",
            provider.provider_name,
            getattr(provider, "model", "unknown"),
            provider_req.temperature,
            provider_req.max_tokens,
            len(provider_req.messages),
        )
        response = await self._execute(provider, provider_req)

        logger.info(
            "conversation.generate_response: provider_returned "
            "success=%s model=%s finish_reason=%s content_len=%d error=%s",
            response.success if response is not None else "raised-exception",
            response.model if response is not None else "unknown",
            response.finish_reason if response is not None else "unknown",
            len(response.content) if response is not None else 0,
            (
                response.error
                if response is not None
                else "exception traceback logged above"
            ),
        )

        if response is not None and response.success and response.content:
            citations = extract_citations(response.content, assembler.citation_map)
            return response.content, citations

        logger.error(
            "AI conversation fallback triggered: "
            "provider=%s model=%s success=%s error=%s",
            provider.provider_name,
            getattr(provider, "model", "unknown"),
            response.success if response is not None else "raised-exception",
            (
                response.error
                if response is not None
                else "exception traceback logged above"
            ),
        )

        if response is not None and response.error:
            return f"Provider Error:\n{response.error}", []

        return (
            f"I received your question about the {session.persona_id} "
            f"perspective. The AI analysis engine encountered an issue "
            f"processing your request. Please try again.",
            [],
        )

    # ------------------------------------------------------------------ #
    # Streaming-ready seams
    # ------------------------------------------------------------------ #
    async def _build_messages(
        self,
        session: ConversationSession,
        user_question: str,
    ) -> tuple[list[dict], AssembledContext]:
        """Build (messages, assembler) for the provider request.

        Streaming later only needs to replace ``_execute``; this method is
        shared between streaming and non-streaming paths.
        """
        project = await self._load_project(session.project_id)
        context = await self._load_context(session.project_id)
        intelligence = await self._load_latest_intelligence(session.project_id)
        knowledge_items = await self._load_knowledge()
        logger.info(
            "conversation.generate_response: context_loaded "
            "project=%s context=%s intelligence=%s knowledge_items=%d",
            project is not None,
            context is not None,
            intelligence is not None,
            len(knowledge_items),
        )

        assembler = ContextAssembler(persona_id=session.persona_id)
        assembled = assembler.assemble(
            project=project,
            context=context,
            intelligence=intelligence,
            knowledge_items=knowledge_items,
            user_question=user_question,
        )

        messages: list[dict] = [{"role": "system", "content": assembled.system_prompt}]
        for turn in session.turns[-_MAX_HISTORY_TURNS:]:
            role = "user" if turn.role == "user" else "assistant"
            messages.append({"role": role, "content": turn.content})
        messages.append({"role": "user", "content": user_question})
        return messages, assembled

    async def _execute(
        self,
        provider: AIProvider,
        provider_req: ProviderRequest,
    ):
        """Execute the provider request.

        Streaming will replace this single call site with a chunked variant;
        everything upstream is already streaming-agnostic.
        """
        try:
            return await provider.execute(provider_req)
        except Exception:
            logger.exception(
                "AI provider raised while generating conversation response: "
                "provider=%s model=%s",
                provider.provider_name,
                getattr(provider, "model", "unknown"),
            )
            return None

    # ------------------------------------------------------------------ #
    # Data loading
    # ------------------------------------------------------------------ #
    async def _get_provider(self) -> AIProvider:
        if self._provider is not None:
            logger.info(
                "conversation._get_provider: using cached provider=%s model=%s",
                self._provider.provider_name,
                getattr(self._provider, "model", "unknown"),
            )
            return self._provider
        self._provider = ProviderFactory().resolve()
        logger.info(
            "conversation._get_provider: resolved provider=%s model=%s",
            self._provider.provider_name,
            getattr(self._provider, "model", "unknown"),
        )
        return self._provider

    async def _load_project(self, project_id: str | None):
        if not project_id:
            return None
        try:
            return await self.project_repo.get(uuid.UUID(project_id))
        except Exception:
            return None

    async def _load_context(self, project_id: str | None):
        if not project_id:
            return None
        try:
            contexts, _ = await self.context_repo.search(
                filters={"project_id": uuid.UUID(project_id)},
                limit=1,
            )
            return contexts[0] if contexts else None
        except Exception:
            return None

    async def _load_latest_intelligence(self, project_id: str | None):
        if not project_id:
            return None
        try:
            items, _ = await self.migration_repo.search(
                filters={"project_id": uuid.UUID(project_id)},
                limit=1,
            )
            return items[0] if items else None
        except Exception:
            return None

    async def _load_knowledge(self):
        try:
            items, _ = await self.knowledge_repo.search(limit=50)
            return items
        except Exception:
            return []
