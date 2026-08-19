from __future__ import annotations

import json
import time
from typing import Any, cast

from migration_intelligence.schemas.ai_capability import (
    CapabilityRequest,
    CapabilityResponse,
    ProviderRequest,
)
from migration_intelligence.services.prompt_manager import (
    PromptRenderer,
    PromptRepository,
)
from migration_intelligence.services.provider_interface import AIProvider


class RequestBuilder:
    def __init__(
        self, prompt_repo: PromptRepository, renderer: PromptRenderer | None = None
    ):
        self.prompt_repo = prompt_repo
        self.renderer = renderer or PromptRenderer()

    def build(
        self,
        capability: str,
        context: dict | None = None,
        evidence: list[dict] | None = None,
        persona: str | None = None,
    ) -> CapabilityRequest:
        prompt = self.prompt_repo.get_by_name(capability)
        context = context or {}

        if prompt:
            variables = {}
            variables.update(context)
            if evidence:
                variables["evidence"] = json.dumps(evidence, indent=2)
            rendered = self.renderer.render(prompt, variables)

            return CapabilityRequest(
                capability=capability,
                input_artifacts={
                    "prompt": rendered.content,
                    "context": context,
                    "evidence": evidence or [],
                },
                context={
                    "persona": persona or "general",
                    "has_evidence": bool(evidence),
                },
                output_format="json",
            )

        return CapabilityRequest(
            capability=capability,
            input_artifacts={
                "context": context,
                "evidence": evidence or [],
            },
            context={"persona": persona or "general"},
        )


class AIExecutionService:
    def __init__(self, provider: AIProvider):
        self.provider = provider

    async def execute(
        self,
        request: CapabilityRequest,
        *,
        retries: int = 2,
        timeout: int = 60,
    ) -> CapabilityResponse:
        messages = []
        prompt = request.input_artifacts.get("prompt", "")
        if prompt:
            messages.append({"role": "user", "content": prompt})

        if not messages:
            messages.append(
                {
                    "role": "user",
                    "content": json.dumps(
                        request.input_artifacts.get("context", {}), indent=2
                    ),
                }
            )

        provider_req = ProviderRequest(
            messages=messages,
            max_tokens=timeout * 10,
            response_format="json_object" if request.output_format == "json" else None,
        )

        last_error = None
        for attempt in range(retries + 1):
            try:
                start = time.time()
                response = await self.provider.execute(provider_req)
                elapsed = time.time() - start

                if not response.success:
                    last_error = response.error
                    continue

                structured = self._parse_response(response.content)

                return CapabilityResponse(
                    request_id=request.request_id,
                    capability=request.capability,
                    structured_result=structured,
                    confidence=0.8 if response.finish_reason == "stop" else 0.5,
                    validation_status="pending",
                    metadata={
                        "provider": self.provider.provider_name,
                        "model": response.model,
                        "duration_ms": round(elapsed * 1000, 2),
                        "usage": response.usage,
                        "attempts": attempt + 1,
                    },
                )
            except Exception as e:
                last_error = str(e)

        return CapabilityResponse(
            request_id=request.request_id,
            capability=request.capability,
            validation_status="failed",
            metadata={"error": last_error},
        )

    @staticmethod
    def _parse_response(content: str) -> dict[str, Any]:
        try:
            return cast(dict[str, Any], json.loads(content))
        except (json.JSONDecodeError, ValueError):
            return {"text": content}


class OutputValidator:
    @staticmethod
    def validate_json(response: CapabilityResponse) -> CapabilityResponse:
        if response.structured_result:
            response.validation_status = "validated"
        elif response.metadata.get("error"):
            response.validation_status = "failed"
        else:
            response.validation_status = "requires_review"
        return response

    @staticmethod
    def validate_schema(
        response: CapabilityResponse, expected_fields: list[str]
    ) -> CapabilityResponse:
        if not response.structured_result:
            response.validation_status = "failed"
            return response

        missing = [f for f in expected_fields if f not in response.structured_result]
        if missing:
            response.validation_status = "partial"
            response.metadata["missing_fields"] = missing
        else:
            response.validation_status = "validated"

        return response

    @staticmethod
    def repair_json(content: str) -> dict[str, Any] | None:
        try:
            return cast(dict[str, Any], json.loads(content))
        except json.JSONDecodeError:
            import re

            match = re.search(r"\{.*\}", content, re.DOTALL)
            if match:
                try:
                    return cast(dict[str, Any], json.loads(match.group()))
                except json.JSONDecodeError:
                    pass
        return None
