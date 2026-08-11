import asyncio
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

from migration_intelligence.core.logging import get_logger

logger = get_logger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def async_retry(
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 10.0,
    exponential: bool = True,
    allowed_exceptions: tuple[type[Exception], ...] | None = None,
) -> Callable[[F], F]:
    def decorator(func: F) -> F:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception: Exception | None = None
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if allowed_exceptions and not isinstance(e, allowed_exceptions):
                        raise
                    if attempt == max_retries:
                        logger.error(
                            "Operation failed after all retries",
                            extra={
                                "function": func.__name__,
                                "attempt": attempt,
                                "error": str(e),
                            },
                        )
                        raise
                    delay = min(
                        base_delay * (2**attempt if exponential else 1), max_delay
                    )
                    logger.info(
                        "Retrying operation",
                        extra={
                            "function": func.__name__,
                            "attempt": attempt + 1,
                            "max_retries": max_retries,
                            "delay": round(delay, 2),
                            "error": str(e),
                        },
                    )
                    await asyncio.sleep(delay)
            raise last_exception  # type: ignore[misc]

        return wrapper  # type: ignore[return-value]

    return decorator
