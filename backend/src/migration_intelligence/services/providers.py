from __future__ import annotations

import asyncio
import json
import os
import traceback
from dataclasses import dataclass
from typing import Any

from migration_intelligence.core.logging import get_logger
from migration_intelligence.schemas.ai_capability import (
    ProviderRequest,
    ProviderResponse,
)
from migration_intelligence.services.provider_interface import AIProvider

_DEFAULT_MODEL = "gpt-4o-mini"
_DEFAULT_GEMINI_MODEL = "gemini-2.5-flash-lite"

logger = get_logger(__name__)


@dataclass
class NoOpProvider(AIProvider):
    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        return ProviderResponse(
            content=(
                "I'm ready to analyze your migration project. "
                "To enable AI-powered responses, set LLM_PROVIDER (and the "
                "matching provider API key) in your environment. Until then, "
                "I can confirm your question was received."
            ),
            model="noop",
            finish_reason="stop",
        )

    async def health(self) -> bool:
        return False

    @property
    def provider_name(self) -> str:
        return "noop"


@dataclass
class OpenAIProvider(AIProvider):
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = _DEFAULT_MODEL

    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": request.model or self.model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.response_format:
            body["response_format"] = {"type": request.response_format}

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=body,
                )
                data = resp.json()
                choice = data["choices"][0]
                usage = data.get("usage", {})
                return ProviderResponse(
                    content=choice["message"]["content"],
                    model=data.get("model", self.model),
                    usage={
                        "prompt_tokens": usage.get("prompt_tokens", 0),
                        "completion_tokens": usage.get("completion_tokens", 0),
                        "total_tokens": usage.get("total_tokens", 0),
                    },
                    finish_reason=choice.get("finish_reason", ""),
                )
        except Exception as e:
            return ProviderResponse(success=False, error=str(e))

    async def health(self) -> bool:
        try:
            import httpx

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{self.base_url}/models")
                return resp.status_code == 200
        except Exception:
            return False

    @property
    def provider_name(self) -> str:
        return "openai"


@dataclass
class OpenRouterProvider(AIProvider):
    api_key: str = ""
    model: str = "openai/gpt-4o-mini"

    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": request.model or self.model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=body,
                )
                data = resp.json()
                choice = data["choices"][0]
                usage = data.get("usage", {})
                return ProviderResponse(
                    content=choice["message"]["content"],
                    model=data.get("model", self.model),
                    usage={
                        "prompt_tokens": usage.get("prompt_tokens", 0),
                        "completion_tokens": usage.get("completion_tokens", 0),
                        "total_tokens": usage.get("total_tokens", 0),
                    },
                    finish_reason=choice.get("finish_reason", ""),
                )
        except Exception as e:
            return ProviderResponse(success=False, error=str(e))

    async def health(self) -> bool:
        try:
            import httpx

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    "https://openrouter.ai/api/v1/auth/key",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                return resp.status_code == 200
        except Exception:
            return False

    @property
    def provider_name(self) -> str:
        return "openrouter"


@dataclass
class LocalProvider(AIProvider):
    base_url: str = "http://localhost:1234/v1"
    model: str = "local-model"

    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        import httpx

        headers = {"Content-Type": "application/json"}
        body = {
            "model": request.model or self.model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=body,
                )
                data = resp.json()
                choice = data["choices"][0]
                return ProviderResponse(
                    content=choice["message"]["content"],
                    model=data.get("model", self.model),
                    finish_reason=choice.get("finish_reason", ""),
                )
        except Exception as e:
            return ProviderResponse(success=False, error=str(e))

    async def health(self) -> bool:
        try:
            import httpx

            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/models")
                return resp.status_code == 200
        except Exception:
            return False

    @property
    def provider_name(self) -> str:
        return "local"


@dataclass
class MockProvider(AIProvider):
    fixed_response: str = "Mock AI response."
    fail_health: bool = False

    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        if request.response_format == "json_object":
            content = json.dumps({"result": self.fixed_response})
        else:
            content = self.fixed_response

        return ProviderResponse(
            content=content,
            model="mock-model",
            usage={
                "prompt_tokens": 0,
                "completion_tokens": len(content),
                "total_tokens": 0,
            },
            finish_reason="stop",
        )

    async def health(self) -> bool:
        return not self.fail_health

    @property
    def provider_name(self) -> str:
        return "mock"


@dataclass
class GeminiProvider(AIProvider):
    api_key: str = ""
    model: str = _DEFAULT_GEMINI_MODEL

    def _import_sdk(self):
        from google import genai

        return genai

    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        logger.info(
            "gemini.execute: entered model=%s api_key_present=%s",
            self.model,
            bool(self.api_key),
        )
        try:
            genai = self._import_sdk()
        except ImportError as e:
            logger.error(
                "gemini.execute: EARLY RETURN at _import_sdk - "
                "google-genai SDK not installed: %s",
                e,
            )
            logger.exception(
                "gemini.execute: import traceback "
                "(root cause: package missing in venv)",
            )
            return ProviderResponse(
                success=False,
                error=f"google-genai SDK is not installed: {e}",
            )
        logger.info(
            "gemini.execute: sdk_imported module=%s version=%s",
            getattr(genai, "__name__", "unknown"),
            getattr(genai, "__version__", "unknown"),
        )

        try:
            client = genai.Client(
                api_key=self.api_key,
                http_options=genai.types.HttpOptions(timeout=self._timeout_ms()),
            )
        except Exception as e:
            logger.error(
                "gemini.execute: EARLY RETURN at genai.Client - "
                "Gemini configuration failed: %s",
                e,
            )
            logger.error(
                "gemini.execute: google_error_payload=%s",
                json.dumps(self._describe_error(e), default=str),
            )
            logger.exception(
                "gemini.execute: configuration failure traceback: model=%s",
                self.model,
            )
            return ProviderResponse(
                success=False,
                error=f"Gemini configuration failed: {e}",
            )

        system_instruction, contents = self.build_payload(request.messages)
        if not contents:
            logger.error(
                "gemini.execute: EARLY RETURN - no user/assistant messages in request "
                "(request_message_count=%d)",
                len(request.messages),
            )
            return ProviderResponse(
                success=False,
                error="No user/assistant messages provided in request",
            )
        logger.info(
            "gemini.execute: request_to_gemini system_instruction_len=%d contents=%s",
            len(system_instruction or ""),
            [
                {
                    "role": c.get("role"),
                    "text": (c.get("parts") or [{}])[0].get("text"),
                }
                for c in contents
            ],
        )

        config = genai.types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=self._temperature(request),
            max_output_tokens=self._max_tokens(request),
        )
        logger.info(
            "gemini.execute: generation_config temperature=%s max_output_tokens=%s",
            self._temperature(request),
            self._max_tokens(request),
        )

        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=self.model,
                contents=contents,
                config=config,
            )
        except Exception as e:
            logger.error(
                "gemini.execute: EARLY RETURN at client.models.generate_content - "
                "Gemini API error payload: %s",
                json.dumps(self._describe_error(e), default=str),
            )
            logger.exception(
                "gemini.execute: Gemini API request failed traceback: model=%s",
                self.model,
            )
            return self._full_error_response(e)

        logger.info(
            "gemini.execute: raw_response "
            "response_type=%s text_len=%d finish_reason=%s "
            "candidates=%d prompt_feedback=%s",
            type(response).__name__,
            len(getattr(response, "text", "") or ""),
            self._map_finish_reason(response),
            len(getattr(response, "candidates", []) or []),
            getattr(response, "prompt_feedback", None),
        )

        text = getattr(response, "text", None)
        if not text:
            logger.error(
                "gemini.execute: EARLY RETURN - empty text in Gemini response "
                "(finish_reason=%s prompt_feedback=%s)",
                self._map_finish_reason(response),
                getattr(response, "prompt_feedback", None),
            )
            return ProviderResponse(
                success=False,
                error="Empty response from Gemini API",
            )

        usage = getattr(response, "usage_metadata", None)
        finish_reason = self._map_finish_reason(response)

        return ProviderResponse(
            content=text,
            model=self.model,
            usage=self._map_usage(usage),
            finish_reason=finish_reason,
        )

    @staticmethod
    def _timeout_ms() -> int:
        try:
            return int(float(os.getenv("LLM_TIMEOUT", "60")) * 1000)
        except ValueError:
            return 60000

    @staticmethod
    def _temperature(request: ProviderRequest) -> float:
        try:
            return float(os.getenv("LLM_TEMPERATURE", request.temperature))
        except ValueError:
            return request.temperature

    @staticmethod
    def _max_tokens(request: ProviderRequest) -> int:
        try:
            return int(os.getenv("LLM_MAX_TOKENS", request.max_tokens))
        except ValueError:
            return request.max_tokens

    @staticmethod
    def _full_error_response(exc: Exception) -> ProviderResponse:
        details = GeminiProvider._describe_error(exc)
        error_body = (
            details.get("details")
            or details.get("response_payload")
            or details.get("errors")
            or details.get("gemini_message")
            or str(exc)
        )
        stack = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        return ProviderResponse(
            success=False,
            error=f"exception_type={type(exc).__name__}\n"
            f"exception_message={exc}\n"
            f"gemini_status_code={details.get('status_code')}\n"
            f"gemini_error_body={json.dumps(error_body, default=str)}\n"
            f"stack_trace={stack}",
        )

    @staticmethod
    def _describe_error(exc: Exception) -> dict:
        payload: dict = {"type": type(exc).__name__, "message": str(exc)}
        status_code = getattr(exc, "code", None)
        response_obj = getattr(exc, "response", None)
        if status_code is None and response_obj is not None:
            status_code = getattr(response_obj, "status_code", None)
        payload["status_code"] = status_code
        error_code = getattr(exc, "reason", None) or getattr(exc, "error_code", None)
        if error_code is not None:
            payload["error_code"] = error_code
        status = getattr(exc, "status", None)
        if status is not None:
            payload["status"] = status
        message = getattr(exc, "message", None)
        if message is not None:
            payload["gemini_message"] = message
        if response_obj is not None:
            try:
                payload["response_payload"] = response_obj.json()
            except Exception:
                text = getattr(response_obj, "text", None)
                if text is not None:
                    payload["response_payload"] = text
        errors = getattr(exc, "errors", None) or getattr(exc, "details", None)
        if errors:
            payload["errors"] = errors
        return payload

    async def health(self) -> bool:
        try:
            genai = self._import_sdk()
            client = genai.Client(api_key=self.api_key)
            models = await asyncio.to_thread(client.models.list)
            model_names = [getattr(m, "name", "") for m in models]
            return any(self.model in name for name in model_names)
        except Exception:
            return False

    @staticmethod
    def build_payload(messages: list[dict]) -> tuple[str | None, list[dict]]:
        system_parts: list[str] = []
        contents: list[dict] = []
        for msg in messages:
            role = (msg.get("role") or "").lower()
            content = msg.get("content") or ""
            if role == "system":
                system_parts.append(content)
            else:
                gemini_role = "model" if role == "assistant" else "user"
                contents.append({"role": gemini_role, "parts": [{"text": content}]})
        system_instruction = "\n\n".join(p for p in system_parts if p) or None
        return system_instruction, contents

    @staticmethod
    def _map_usage(usage) -> dict:
        if usage is None:
            return {}
        return {
            "prompt_tokens": getattr(usage, "prompt_token_count", 0) or 0,
            "completion_tokens": getattr(usage, "candidates_token_count", 0) or 0,
            "total_tokens": getattr(usage, "total_token_count", 0) or 0,
        }

    @staticmethod
    def _map_finish_reason(response) -> str:
        candidates = getattr(response, "candidates", None)
        if not candidates:
            return ""
        reason = getattr(candidates[0], "finish_reason", "")
        if hasattr(reason, "name"):
            return str(reason.name)
        return str(reason)

    @staticmethod
    def _map_error(exc: Exception) -> ProviderResponse:
        genai_errors: Any = None
        try:
            from google.genai import errors as genai_errors
        except ImportError:
            pass

        if genai_errors is not None and isinstance(exc, genai_errors.APIError):
            code = getattr(exc, "code", None)
            status = (getattr(exc, "status", "") or "").upper()
            status_mapping = {
                "UNAUTHENTICATED": "invalid API key",
                "PERMISSION_DENIED": "invalid API key or permission denied",
                "RESOURCE_EXHAUSTED": "quota exceeded",
                "NOT_FOUND": "model not found or unavailable",
                "DEADLINE_EXCEEDED": "request timed out",
                "UNAVAILABLE": "service unavailable",
            }
            if status in status_mapping:
                return ProviderResponse(
                    success=False,
                    error=f"Gemini API error: {status_mapping[status]}",
                )
            code_mapping = {
                401: "invalid API key",
                403: "invalid API key or permission denied",
                404: "model not found or unavailable",
                429: "quota exceeded",
                408: "request timed out",
                504: "request timed out",
                500: "service unavailable",
                502: "service unavailable",
                503: "service unavailable",
            }
            if code in code_mapping:
                return ProviderResponse(
                    success=False,
                    error=f"Gemini API error: {code_mapping[code]}",
                )

        gcp_exc: Any = None
        try:
            from google.api_core import exceptions as gcp_exc
        except ImportError:
            pass

        if gcp_exc is not None:
            mapping = {
                gcp_exc.PermissionDenied: "invalid API key or permission denied",
                gcp_exc.Unauthenticated: "invalid API key",
                gcp_exc.ResourceExhausted: "quota exceeded",
                gcp_exc.NotFound: "model not found or unavailable",
                gcp_exc.DeadlineExceeded: "request timed out",
                gcp_exc.ServiceUnavailable: "service unavailable",
            }
            for exc_cls, detail in mapping.items():
                if isinstance(exc, exc_cls):
                    return ProviderResponse(
                        success=False,
                        error=f"Gemini API error: {detail}",
                    )

        message = str(exc).lower()
        tokens: tuple[str, ...] = ("api key", "permission", "authentication")
        if any(token in message for token in tokens):
            return ProviderResponse(
                success=False,
                error="Gemini API error: invalid API key or permission denied",
            )
        tokens = ("quota", "rate limit", "resource exhausted")
        if any(token in message for token in tokens):
            return ProviderResponse(
                success=False,
                error="Gemini API error: quota exceeded",
            )
        tokens = ("not found", "model")
        if any(token in message for token in tokens):
            return ProviderResponse(
                success=False,
                error="Gemini API error: model not found or unavailable",
            )
        tokens = ("timeout", "deadline")
        if any(token in message for token in tokens):
            return ProviderResponse(
                success=False,
                error="Gemini API error: request timed out",
            )
        return ProviderResponse(success=False, error=f"Gemini API error: {exc}")

    @property
    def provider_name(self) -> str:
        return "gemini"
