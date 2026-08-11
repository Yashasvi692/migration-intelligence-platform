import types

import pytest
from migration_intelligence.schemas.ai_capability import ProviderRequest
from migration_intelligence.services.provider_manager import ProviderFactory
from migration_intelligence.services.providers import GeminiProvider


class _FakeCandidate:
    def __init__(self, finish_reason="STOP"):
        self.finish_reason = finish_reason


class _FakeUsage:
    def __init__(self, prompt=10, candidates=5, total=15):
        self.prompt_token_count = prompt
        self.candidates_token_count = candidates
        self.total_token_count = total


class _FakeResponse:
    def __init__(self, text="Hello from Gemini", usage=None, finish_reason="STOP"):
        self.text = text
        self.usage_metadata = usage
        self.candidates = [_FakeCandidate(finish_reason)]


class _FakeGenerateContentConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class _FakeHttpOptions:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class _FakeClientModels:
    def __init__(self, response=None, exc=None, models=None):
        self._response = response
        self._exc = exc
        self._models = models
        self.last_contents = None
        self.last_config = None

    def generate_content(self, model, contents=None, config=None):
        self.last_contents = contents
        self.last_config = config
        if self._exc is not None:
            raise self._exc
        return self._response

    def list(self):
        return self._models or [
            types.SimpleNamespace(name="models/gemini-2.5-flash-lite")
        ]


class _FakeClient:
    def __init__(self, models=None, **kwargs):
        self.kwargs = kwargs
        self.models = models


def _make_genai(response=None, exc=None, models=None):
    class _Client:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.models = _FakeClientModels(
                response=response,
                exc=exc,
                models=models,
            )

    module = types.ModuleType("google.genai")
    module.Client = _Client
    module.types = types.SimpleNamespace(
        GenerateContentConfig=_FakeGenerateContentConfig,
        HttpOptions=_FakeHttpOptions,
    )
    module.__version__ = "2.16.0"
    return module


def _make_genai_error(code, status):
    from google.genai import errors as genai_errors

    return genai_errors.ClientError(
        code=code,
        response_json={"error": {"code": code, "status": status}},
    )


class TestGeminiProviderIdentity:
    def test_provider_name(self):
        assert GeminiProvider(api_key="test-key").provider_name == "gemini"

    def test_default_model(self):
        assert GeminiProvider(api_key="test-key").model == "gemini-2.5-flash-lite"


class TestProviderFactory:
    def test_factory_creates_gemini(self, monkeypatch):
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.delenv("LLM_MODEL", raising=False)
        provider = ProviderFactory().create("gemini")
        assert isinstance(provider, GeminiProvider)
        assert provider.api_key == "test-key"
        assert provider.model == "gemini-2.5-flash-lite"

    def test_factory_creation_with_explicit_config(self):
        provider = ProviderFactory().create("gemini", api_key="abc", model="gemini-pro")
        assert isinstance(provider, GeminiProvider)
        assert provider.api_key == "abc"
        assert provider.model == "gemini-pro"

    def test_factory_uses_llm_model_env(self, monkeypatch):
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setenv("LLM_MODEL", "gemini-custom")
        provider = ProviderFactory().create("gemini")
        assert provider.model == "gemini-custom"

    def test_factory_caches_provider_instance(self, monkeypatch):
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        factory = ProviderFactory()
        first = factory.create("gemini")
        second = factory.create("gemini")
        assert first is second

    def test_factory_unknown_provider_raises(self):
        with pytest.raises(ValueError):
            ProviderFactory().create("unknown-provider")

    def test_factory_still_supports_existing_providers(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
        monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
        factory = ProviderFactory()
        assert factory.create("openai").provider_name == "openai"
        assert factory.create("mock").provider_name == "mock"
        assert factory.create("gemini").provider_name == "gemini"


class TestRequestMapping:
    def test_build_payload_maps_messages(self):
        system, contents = GeminiProvider.build_payload(
            [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there"},
            ]
        )
        assert system == "You are a helpful assistant."
        assert contents == [
            {"role": "user", "parts": [{"text": "Hello"}]},
            {"role": "model", "parts": [{"text": "Hi there"}]},
        ]

    def test_build_payload_without_system_message(self):
        system, contents = GeminiProvider.build_payload(
            [{"role": "user", "content": "Question"}]
        )
        assert system is None
        assert len(contents) == 1
        assert contents[0]["role"] == "user"

    def test_build_payload_joins_multiple_system_messages(self):
        system, contents = GeminiProvider.build_payload(
            [
                {"role": "system", "content": "Be concise."},
                {"role": "system", "content": "Use markdown."},
                {"role": "user", "content": "Go"},
            ]
        )
        assert system == "Be concise.\n\nUse markdown."
        assert len(contents) == 1

    def test_build_payload_empty_messages(self):
        system, contents = GeminiProvider.build_payload([])
        assert system is None
        assert contents == []


class TestResponseMapping:
    @pytest.mark.asyncio
    async def test_execute_success(self, monkeypatch):
        response = _FakeResponse(
            text="Best practice: upgrade dependencies",
            usage=_FakeUsage(),
        )
        genai = _make_genai(response=response)
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)

        provider = GeminiProvider(api_key="test-key", model="gemini-2.5-flash-lite")
        result = await provider.execute(
            ProviderRequest(
                messages=[
                    {"role": "system", "content": "Be concise."},
                    {"role": "user", "content": "What is the best practice?"},
                ]
            )
        )
        assert result.success is True
        assert result.content == "Best practice: upgrade dependencies"
        assert result.model == "gemini-2.5-flash-lite"
        assert result.usage["prompt_tokens"] == 10
        assert result.usage["completion_tokens"] == 5
        assert result.usage["total_tokens"] == 15
        assert result.finish_reason == "STOP"

    def test_map_usage_none(self):
        assert GeminiProvider._map_usage(None) == {}

    def test_map_finish_reason_enum_like(self):
        response = _FakeResponse(finish_reason=types.SimpleNamespace(name="MAX_TOKENS"))
        assert GeminiProvider._map_finish_reason(response) == "MAX_TOKENS"


class TestFailureHandling:
    @pytest.mark.asyncio
    async def test_execute_sdk_not_installed(self, monkeypatch):
        def _raise_import_error(self):
            raise ImportError("No module named 'google'")

        monkeypatch.setattr(GeminiProvider, "_import_sdk", _raise_import_error)
        provider = GeminiProvider(api_key="test-key")
        result = await provider.execute(
            ProviderRequest(messages=[{"role": "user", "content": "hi"}])
        )
        assert result.success is False
        assert "SDK is not installed" in result.error

    @pytest.mark.asyncio
    async def test_execute_empty_response(self, monkeypatch):
        genai = _make_genai(response=_FakeResponse(text=""))
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)
        provider = GeminiProvider(api_key="test-key")
        result = await provider.execute(
            ProviderRequest(messages=[{"role": "user", "content": "hi"}])
        )
        assert result.success is False
        assert "Empty response" in result.error

    @pytest.mark.asyncio
    async def test_execute_no_user_messages(self, monkeypatch):
        genai = _make_genai(response=_FakeResponse())
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)
        provider = GeminiProvider(api_key="test-key")
        result = await provider.execute(
            ProviderRequest(messages=[{"role": "system", "content": "x"}])
        )
        assert result.success is False
        assert "No user/assistant messages" in result.error

    @pytest.mark.asyncio
    async def test_execute_provider_raise_returns_error(self, monkeypatch):
        genai = _make_genai(exc=Exception("PermissionDenied: invalid API key"))
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)
        provider = GeminiProvider(api_key="bad-key")
        result = await provider.execute(
            ProviderRequest(messages=[{"role": "user", "content": "hi"}])
        )
        assert result.success is False
        assert "invalid API key" in result.error

    @pytest.mark.parametrize(
        "message,expected",
        [
            (
                "403 PermissionDenied: requests are missing a valid API key.",
                "invalid API key",
            ),
            ("429 ResourceExhausted: Quota exceeded for requests.", "quota exceeded"),
            ("404 NotFound: model 'gemini-x' not found", "model not found"),
            ("DeadlineExceeded: request timeout.", "timed out"),
        ],
    )
    def test_map_error_classification(self, message, expected):
        result = GeminiProvider._map_error(Exception(message))
        assert result.success is False
        assert expected in result.error

    @pytest.mark.parametrize(
        "code,status,expected",
        [
            (401, "UNAUTHENTICATED", "invalid API key"),
            (403, "PERMISSION_DENIED", "invalid API key or permission denied"),
            (404, "NOT_FOUND", "model not found"),
            (429, "RESOURCE_EXHAUSTED", "quota exceeded"),
            (503, "UNAVAILABLE", "service unavailable"),
            (504, "DEADLINE_EXCEEDED", "timed out"),
        ],
    )
    def test_map_error_genai_errors(self, code, status, expected):
        exc = _make_genai_error(code=code, status=status)
        result = GeminiProvider._map_error(exc)
        assert result.success is False
        assert expected in result.error

    @pytest.mark.asyncio
    async def test_execute_passes_config_and_contents(self, monkeypatch):
        monkeypatch.delenv("LLM_TEMPERATURE", raising=False)
        monkeypatch.delenv("LLM_MAX_TOKENS", raising=False)
        genai = _make_genai(response=_FakeResponse())
        client = genai.Client()
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)
        monkeypatch.setattr(
            genai.Client,
            "__init__",
            lambda self, **kwargs: setattr(self, "models", client.models),
        )
        provider = GeminiProvider(api_key="test-key")
        await provider.execute(
            ProviderRequest(
                messages=[{"role": "user", "content": "hi"}],
                temperature=0.5,
                max_tokens=777,
            )
        )
        assert client.models.last_contents == [
            {"role": "user", "parts": [{"text": "hi"}]}
        ]
        assert client.models.last_config.kwargs["temperature"] == 0.5
        assert client.models.last_config.kwargs["max_output_tokens"] == 777


class TestTimeoutEnv:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("60", 60000),
            ("1.5", 1500),
            ("0", 0),
        ],
    )
    def test_timeout_ms_parses_seconds(self, monkeypatch, raw, expected):
        monkeypatch.setenv("LLM_TIMEOUT", raw)
        assert GeminiProvider._timeout_ms() == expected

    def test_timeout_ms_defaults_when_unset(self, monkeypatch):
        monkeypatch.delenv("LLM_TIMEOUT", raising=False)
        assert GeminiProvider._timeout_ms() == 60000

    def test_timeout_ms_defaults_on_invalid(self, monkeypatch):
        monkeypatch.setenv("LLM_TIMEOUT", "abc")
        assert GeminiProvider._timeout_ms() == 60000


class TestGenerationConfigEnv:
    def test_temperature_uses_env_when_set(self, monkeypatch):
        monkeypatch.setenv("LLM_TEMPERATURE", "0.2")
        req = ProviderRequest(messages=[], temperature=0.7)
        assert GeminiProvider._temperature(req) == 0.2

    def test_temperature_falls_back_to_request(self, monkeypatch):
        monkeypatch.delenv("LLM_TEMPERATURE", raising=False)
        req = ProviderRequest(messages=[], temperature=0.7)
        assert GeminiProvider._temperature(req) == 0.7

    def test_temperature_falls_back_on_invalid(self, monkeypatch):
        monkeypatch.setenv("LLM_TEMPERATURE", "hot")
        req = ProviderRequest(messages=[], temperature=0.7)
        assert GeminiProvider._temperature(req) == 0.7

    def test_max_tokens_uses_env_when_set(self, monkeypatch):
        monkeypatch.setenv("LLM_MAX_TOKENS", "4096")
        req = ProviderRequest(messages=[], max_tokens=2048)
        assert GeminiProvider._max_tokens(req) == 4096

    def test_max_tokens_falls_back_to_request(self, monkeypatch):
        monkeypatch.delenv("LLM_MAX_TOKENS", raising=False)
        req = ProviderRequest(messages=[], max_tokens=2048)
        assert GeminiProvider._max_tokens(req) == 2048

    @pytest.mark.asyncio
    async def test_execute_config_respects_env_overrides(self, monkeypatch):
        monkeypatch.setenv("LLM_TEMPERATURE", "0.25")
        monkeypatch.setenv("LLM_MAX_TOKENS", "4096")
        genai = _make_genai(response=_FakeResponse())
        client = genai.Client()
        monkeypatch.setattr(
            genai.Client,
            "__init__",
            lambda self, **kwargs: setattr(self, "models", client.models),
        )
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)
        provider = GeminiProvider(api_key="test-key")
        await provider.execute(
            ProviderRequest(
                messages=[{"role": "user", "content": "hi"}],
                temperature=0.7,
                max_tokens=2048,
            )
        )
        kwargs = client.models.last_config.kwargs
        assert kwargs["temperature"] == 0.25
        assert kwargs["max_output_tokens"] == 4096


class TestHealthCheck:
    @pytest.mark.asyncio
    async def test_health_true_when_model_available(self, monkeypatch):
        genai = _make_genai(
            models=[types.SimpleNamespace(name="models/gemini-2.5-flash-lite")]
        )
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)
        provider = GeminiProvider(api_key="test-key", model="gemini-2.5-flash-lite")
        assert await provider.health() is True

    @pytest.mark.asyncio
    async def test_health_false_when_model_unavailable(self, monkeypatch):
        genai = _make_genai(models=[types.SimpleNamespace(name="models/other")])
        monkeypatch.setattr(GeminiProvider, "_import_sdk", lambda self: genai)
        provider = GeminiProvider(api_key="test-key", model="gemini-x")
        assert await provider.health() is False

    @pytest.mark.asyncio
    async def test_health_false_when_sdk_missing(self, monkeypatch):
        def _raise_import_error(self):
            raise ImportError("missing")

        monkeypatch.setattr(GeminiProvider, "_import_sdk", _raise_import_error)
        provider = GeminiProvider(api_key="test-key")
        assert await provider.health() is False
