from __future__ import annotations

import os
from dataclasses import dataclass, field

from migration_intelligence.core.logging import get_logger
from migration_intelligence.services.provider_interface import AIProvider
from migration_intelligence.services.providers import (
    GeminiProvider,
    LocalProvider,
    MockProvider,
    NoOpProvider,
    OpenAIProvider,
    OpenRouterProvider,
)

SUPPORTED_PROVIDERS = ("gemini", "openai", "openrouter", "local", "mock")

logger = get_logger(__name__)


@dataclass
class ProviderFactory:
    _providers: dict[str, AIProvider] = field(default_factory=dict)

    def create(self, provider_type: str, **kwargs) -> AIProvider:
        provider_type = provider_type.lower()

        if provider_type in self._providers:
            return self._providers[provider_type]

        provider: AIProvider
        if provider_type == "openai":
            provider = OpenAIProvider(
                api_key=kwargs.get("api_key", os.getenv("OPENAI_API_KEY", "")),
                model=kwargs.get("model", "gpt-4o-mini"),
            )
        elif provider_type == "openrouter":
            provider = OpenRouterProvider(
                api_key=kwargs.get("api_key", os.getenv("OPENROUTER_API_KEY", "")),
                model=kwargs.get("model", "openai/gpt-4o-mini"),
            )
        elif provider_type == "local":
            provider = LocalProvider(
                base_url=kwargs.get(
                    "base_url",
                    os.getenv("LOCAL_BASE_URL", "http://localhost:1234/v1"),
                ),
            )
        elif provider_type == "mock":
            provider = MockProvider(
                fixed_response=kwargs.get("fixed_response", "Mock AI response."),
            )
        elif provider_type == "gemini":
            provider = GeminiProvider(
                api_key=kwargs.get("api_key", os.getenv("GEMINI_API_KEY", "")),
                model=kwargs.get(
                    "model",
                    os.getenv("LLM_MODEL", "gemini-2.5-flash-lite"),
                ),
            )
        elif provider_type == "noop":
            provider = NoOpProvider()
        else:
            raise ValueError(f"Unknown provider type: {provider_type}")

        self._providers[provider_type] = provider
        return provider

    def resolve(self, **kwargs) -> AIProvider:
        requested = os.getenv("LLM_PROVIDER", "").strip().lower()
        key_state = {
            "gemini_key": bool(os.getenv("GEMINI_API_KEY")),
            "openrouter_key": bool(os.getenv("OPENROUTER_API_KEY")),
            "openai_key": bool(os.getenv("OPENAI_API_KEY")),
            "local_base_url": bool(os.getenv("LOCAL_BASE_URL")),
        }
        logger.info(
            "provider.resolve: LLM_PROVIDER=%r key_state=%s",
            requested,
            key_state,
        )
        if requested:
            if requested not in SUPPORTED_PROVIDERS:
                logger.error(
                    "provider.resolve: unknown LLM_PROVIDER=%s supported=%s",
                    requested,
                    SUPPORTED_PROVIDERS,
                )
                raise ValueError(f"Unknown provider type: {requested}")
            provider = self.create(requested, **kwargs)
            logger.info(
                "provider.resolve: explicit selection provider=%s model=%s",
                provider.provider_name,
                getattr(provider, "model", "unknown"),
            )
            return provider

        if os.getenv("GEMINI_API_KEY"):
            provider = self.create("gemini", **kwargs)
        elif os.getenv("OPENROUTER_API_KEY"):
            provider = self.create("openrouter", **kwargs)
        elif os.getenv("OPENAI_API_KEY"):
            provider = self.create("openai", **kwargs)
        elif os.getenv("LOCAL_BASE_URL"):
            provider = self.create("local", **kwargs)
        else:
            provider = self.create("noop")
        logger.info(
            "provider.resolve: auto-detected provider=%s model=%s",
            provider.provider_name,
            getattr(provider, "model", "unknown"),
        )
        return provider

    def get(self, provider_type: str) -> AIProvider | None:
        return self._providers.get(provider_type)

    def list_available(self) -> list[str]:
        return list(self._providers.keys())


async def check_provider_health(provider: AIProvider) -> dict:
    try:
        healthy = await provider.health()
        return {"provider": provider.provider_name, "healthy": healthy}
    except Exception as e:
        return {"provider": provider.provider_name, "healthy": False, "error": str(e)}


async def check_all_providers(factory: ProviderFactory) -> list[dict]:
    results = []
    for name, provider in factory._providers.items():
        result = await check_provider_health(provider)
        results.append(result)
    return results
