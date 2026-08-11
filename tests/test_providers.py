import pytest
from migration_intelligence.schemas.ai_capability import ProviderRequest
from migration_intelligence.services.providers import MockProvider


class TestMockProvider:
    @pytest.mark.asyncio
    async def test_execute_returns_fixed_response(self):
        provider = MockProvider(fixed_response="Hello from mock")
        result = await provider.execute(
            ProviderRequest(messages=[{"role": "user", "content": "Hi"}])
        )
        assert result.success is True
        assert result.content == "Hello from mock"
        assert result.model == "mock-model"

    @pytest.mark.asyncio
    async def test_health_check(self):
        provider = MockProvider()
        assert await provider.health() is True

    @pytest.mark.asyncio
    async def test_fail_health(self):
        provider = MockProvider(fail_health=True)
        assert await provider.health() is False

    @pytest.mark.asyncio
    async def test_json_response_format(self):
        provider = MockProvider(fixed_response="test")
        result = await provider.execute(
            ProviderRequest(messages=[], response_format="json_object")
        )
        assert result.success is True
        import json

        parsed = json.loads(result.content)
        assert parsed["result"] == "test"


class TestProviderFactory:
    def test_creates_mock_provider(self):
        from migration_intelligence.services.provider_manager import ProviderFactory

        factory = ProviderFactory()
        provider = factory.create("mock")
        assert provider.provider_name == "mock"

    def test_creates_openai_provider(self):
        from migration_intelligence.services.provider_manager import ProviderFactory

        factory = ProviderFactory()
        provider = factory.create("openai", api_key="test-key")
        assert provider.provider_name == "openai"

    def test_creates_local_provider(self):
        from migration_intelligence.services.provider_manager import ProviderFactory

        factory = ProviderFactory()
        provider = factory.create("local")
        assert provider.provider_name == "local"

    def test_unknown_provider_raises(self):
        from migration_intelligence.services.provider_manager import ProviderFactory

        factory = ProviderFactory()
        with pytest.raises(ValueError, match="Unknown provider"):
            factory.create("nonexistent")

    def test_reuses_cached_provider(self):
        from migration_intelligence.services.provider_manager import ProviderFactory

        factory = ProviderFactory()
        p1 = factory.create("mock")
        p2 = factory.create("mock")
        assert p1 is p2

    def test_list_available(self):
        from migration_intelligence.services.provider_manager import ProviderFactory

        factory = ProviderFactory()
        factory.create("mock")
        factory.create("openai", api_key="k")
        available = factory.list_available()
        assert "mock" in available
        assert "openai" in available


class TestProviderResolution:
    @pytest.fixture(autouse=True)
    def _clean_env(self, monkeypatch):
        for key in (
            "LLM_PROVIDER",
            "GEMINI_API_KEY",
            "OPENROUTER_API_KEY",
            "OPENAI_API_KEY",
            "LOCAL_BASE_URL",
        ):
            monkeypatch.delenv(key, raising=False)

    def test_explicit_gemini(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "gemini")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "gemini"

    def test_explicit_openrouter(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "openrouter")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "openrouter"

    def test_explicit_openai(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "openai")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "openai"

    def test_explicit_local(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "local")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "local"

    def test_explicit_mock(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "mock")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "mock"

    def test_explicit_is_case_insensitive(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "Gemini")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "gemini"

    def test_unknown_provider_value_raises(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "claude")
        with pytest.raises(ValueError, match="Unknown provider"):
            ProviderFactory().resolve()

    def test_auto_gemini_preferred_when_available(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("GEMINI_API_KEY", "g-key")
        monkeypatch.setenv("OPENROUTER_API_KEY", "or-key")
        monkeypatch.setenv("OPENAI_API_KEY", "oa-key")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "gemini"

    def test_auto_openrouter_when_no_gemini(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("OPENROUTER_API_KEY", "or-key")
        monkeypatch.setenv("OPENAI_API_KEY", "oa-key")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "openrouter"

    def test_auto_openai_when_only_openai(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("OPENAI_API_KEY", "oa-key")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "openai"

    def test_auto_local_when_configured(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LOCAL_BASE_URL", "http://localhost:9999/v1")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "local"

    def test_auto_noop_when_no_provider_configured(self):
        from migration_intelligence.services.provider_manager import ProviderFactory

        provider = ProviderFactory().resolve()
        assert provider.provider_name == "noop"

    def test_auto_ignores_empty_api_keys(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("GEMINI_API_KEY", "")
        monkeypatch.setenv("OPENAI_API_KEY", "")
        provider = ProviderFactory().resolve()
        assert provider.provider_name == "noop"

    def test_resolve_caches_provider(self, monkeypatch):
        from migration_intelligence.services.provider_manager import ProviderFactory

        monkeypatch.setenv("LLM_PROVIDER", "mock")
        factory = ProviderFactory()
        p1 = factory.resolve()
        p2 = factory.resolve()
        assert p1 is p2
