from unittest.mock import AsyncMock

import pytest
from migration_intelligence.services.conversation import ConversationManager
from migration_intelligence.services.conversation_ai_service import (
    ConversationAIService,
)
from migration_intelligence.services.providers import MockProvider, NoOpProvider
from sqlalchemy.ext.asyncio import AsyncSession

_PROVIDER_ENV_VARS = (
    "LLM_PROVIDER",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENAI_API_KEY",
    "LOCAL_BASE_URL",
)


@pytest.fixture
def service():
    session = AsyncMock(spec=AsyncSession)
    return ConversationAIService(db=session, conversation_manager=ConversationManager())


class TestConversationProviderSelection:
    @pytest.mark.asyncio
    async def test_uses_factory_resolve(self, service, monkeypatch):
        provider = MockProvider(fixed_response="hello")
        monkeypatch.setattr(
            "migration_intelligence.services.conversation_ai_service.ProviderFactory.resolve",
            lambda *args, **kwargs: provider,
        )
        assert await service._get_provider() is provider

    @pytest.mark.asyncio
    async def test_caches_provider(self, service, monkeypatch):
        provider = MockProvider()
        monkeypatch.setattr(
            "migration_intelligence.services.conversation_ai_service.ProviderFactory.resolve",
            lambda *args, **kwargs: provider,
        )
        first = await service._get_provider()
        second = await service._get_provider()
        assert first is second

    @pytest.mark.asyncio
    async def test_resolves_noop_when_nothing_configured(self, service, monkeypatch):
        for key in _PROVIDER_ENV_VARS:
            monkeypatch.delenv(key, raising=False)
        provider = await service._get_provider()
        assert isinstance(provider, NoOpProvider)

    @pytest.mark.asyncio
    async def test_respects_explicit_llm_provider(self, service, monkeypatch):
        for key in _PROVIDER_ENV_VARS:
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setenv("LLM_PROVIDER", "openai")
        monkeypatch.setenv("OPENAI_API_KEY", "oa-key")
        provider = await service._get_provider()
        assert provider.provider_name == "openai"

    @pytest.mark.asyncio
    async def test_auto_detects_gemini_first(self, service, monkeypatch):
        for key in _PROVIDER_ENV_VARS:
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setenv("GEMINI_API_KEY", "g-key")
        monkeypatch.setenv("OPENAI_API_KEY", "oa-key")
        provider = await service._get_provider()
        assert provider.provider_name == "gemini"


class TestGenerateResponse:
    @pytest.mark.asyncio
    async def test_generate_response_returns_string(self, service, monkeypatch):
        provider = MockProvider(fixed_response="Hello there.")
        monkeypatch.setattr(
            "migration_intelligence.services.conversation_ai_service.ProviderFactory.resolve",
            lambda *args, **kwargs: provider,
        )
        service.project_repo.get = AsyncMock(return_value=_make_project())
        service.context_repo.search = AsyncMock(return_value=([], 0))
        service.migration_repo.search = AsyncMock(return_value=([], 0))
        service.knowledge_repo.search = AsyncMock(return_value=([], 0))
        session = service.conversation_manager.create_session(persona_id="arch")
        result = await service.generate_response(session, "Summarize the risks")
        assert result == "Hello there."

    @pytest.mark.asyncio
    async def test_citations_returned_when_referenced(self, service, monkeypatch):
        intelligence = _make_intelligence_row()
        session = service.conversation_manager.create_session(
            project_id="00000000-0000-0000-0000-000000000001",
            persona_id="arch",
        )
        service.project_repo.get = AsyncMock(return_value=_make_project())
        service.context_repo.search = AsyncMock(return_value=([], 0))
        service.migration_repo.search = AsyncMock(return_value=([intelligence], 1))
        service.knowledge_repo.search = AsyncMock(return_value=([], 0))
        provider = MockProvider(
            fixed_response="The main risk is downtime (Risk L-001).",
        )
        monkeypatch.setattr(
            "migration_intelligence.services.conversation_ai_service.ProviderFactory.resolve",
            lambda *args, **kwargs: provider,
        )
        content, citations = await service.generate_response_with_citations(
            session, "What are the risks?"
        )
        assert "downtime" in content
        assert len(citations) >= 1
        assert citations[0]["citation_id"] == "L-001"

    @pytest.mark.asyncio
    async def test_memory_includes_history(self, service, monkeypatch):
        intelligence = _make_intelligence_row()
        session = service.conversation_manager.create_session(
            project_id="00000000-0000-0000-0000-000000000002",
            persona_id="dev",
        )
        service.conversation_manager.add_turn(
            session.session_id, "user", "What technologies?"
        )
        service.conversation_manager.add_turn(
            session.session_id, "assistant", "Java and Spring."
        )
        service.project_repo.get = AsyncMock(return_value=_make_project())
        service.context_repo.search = AsyncMock(return_value=([], 0))
        service.migration_repo.search = AsyncMock(return_value=([intelligence], 1))
        service.knowledge_repo.search = AsyncMock(return_value=([], 0))

        captured = {}

        async def _fake_execute(self, provider, req):
            captured["messages"] = req.messages
            return await MockProvider(fixed_response="ok").execute(req)

        monkeypatch.setattr(
            ConversationAIService,
            "_execute",
            _fake_execute,
        )
        await service.generate_response(session, "Tell me more")
        roles = [m["role"] for m in captured["messages"]]
        assert roles == ["system", "user", "assistant", "user"]
        assert captured["messages"][1]["content"] == "What technologies?"
        assert captured["messages"][2]["content"] == "Java and Spring."


def _make_project():
    from types import SimpleNamespace

    return SimpleNamespace(
        name="Legacy App",
        objective="Modernize",
        current_technology="Java EE",
        current_version="7",
        target_technology="Spring Boot",
        target_version="3",
        status="analyzed",
        priority=4,
    )


def _make_intelligence_row():
    import json as _json
    from types import SimpleNamespace

    return SimpleNamespace(
        findings=_json.dumps([]),
        recommendations=_json.dumps([]),
        risk_assessment=_json.dumps(
            [
                {
                    "risk_id": "R01",
                    "description": "Downtime risk",
                    "impact": "high",
                    "confidence": "high",
                }
            ]
        ),
        alternative_analysis=_json.dumps([]),
        supporting_evidence=None,
        confidence_level="high",
    )
