from __future__ import annotations

from abc import ABC, abstractmethod

from migration_intelligence.schemas.ai_capability import (
    ProviderRequest,
    ProviderResponse,
)


class AIProvider(ABC):
    @abstractmethod
    async def execute(self, request: ProviderRequest) -> ProviderResponse: ...

    @abstractmethod
    async def health(self) -> bool: ...

    @property
    @abstractmethod
    def provider_name(self) -> str: ...
