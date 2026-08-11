from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RetryPolicy(str, Enum):
    FIXED = "fixed"
    EXPONENTIAL = "exponential"
    LINEAR = "linear"


@dataclass
class RecoveryConfig:
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    retry_policy: RetryPolicy = RetryPolicy.EXPONENTIAL
    exponential_base: float = 2.0
    jitter: bool = True


@dataclass
class RecoveryStrategy:
    config: RecoveryConfig = field(default_factory=RecoveryConfig)

    def get_delay(self, attempt: int) -> float:
        if self.config.retry_policy == RetryPolicy.FIXED:
            delay = self.config.retry_delay_seconds
        elif self.config.retry_policy == RetryPolicy.LINEAR:
            delay = self.config.retry_delay_seconds * (attempt + 1)
        else:
            delay = self.config.retry_delay_seconds * (
                self.config.exponential_base**attempt
            )
        if self.config.jitter:
            import random

            delay *= 0.5 + random.random()
        return delay


@dataclass
class RecoveryResult:
    success: bool
    attempts: int
    last_error: str | None = None
    result: Any = None


class WorkflowRecovery:
    def __init__(
        self,
        strategy: RecoveryStrategy | None = None,
    ) -> None:
        self._strategy = strategy or RecoveryStrategy()

    async def execute_with_recovery(
        self,
        handler: Callable[..., Coroutine[Any, Any, Any]],
        **kwargs: Any,
    ) -> RecoveryResult:
        last_error: str | None = None
        config = self._strategy.config

        for attempt in range(config.max_retries + 1):
            try:
                result = await handler(**kwargs)
                return RecoveryResult(
                    success=True,
                    attempts=attempt + 1,
                    result=result,
                )
            except Exception as e:
                last_error = str(e)
                if attempt < config.max_retries:
                    delay = self._strategy.get_delay(attempt)
                    await asyncio.sleep(delay)

        return RecoveryResult(
            success=False,
            attempts=config.max_retries + 1,
            last_error=last_error,
        )

    def can_recover(self, error: str) -> bool:
        non_recoverable = [
            "not found",
            "invalid",
            "unauthorized",
            "forbidden",
            "conflict",
        ]
        return not any(keyword in error.lower() for keyword in non_recoverable)


async def default_fallback_handler(
    error: str, context: dict[str, Any] | None = None
) -> None:
    pass
