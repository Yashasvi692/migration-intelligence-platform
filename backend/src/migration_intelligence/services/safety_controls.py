from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from migration_intelligence.schemas.ai_capability import (
    CapabilityResponse,
    ProviderResponse,
)


@dataclass
class HallucinationPrevention:
    @staticmethod
    def ground_response(
        response: CapabilityResponse,
        evidence_context: list[dict] | None = None,
    ) -> CapabilityResponse:
        if not evidence_context:
            response.validation_status = "requires_review"
            response.metadata["grounding"] = "no_evidence_available"
            return response

        evidence_ids = {e.get("knowledge_item_id", "") for e in evidence_context if e}
        response_text = json.dumps(response.structured_result).lower()

        unsupported: list[str] = []
        if response.structured_result:
            for key, value in response.structured_result.items():
                val_str = str(value).lower()
                if isinstance(value, str) and len(value) > 20:
                    if not any(
                        eid in val_str or eid in response_text for eid in evidence_ids
                    ):
                        unsupported.append(key)

        response.metadata["grounding"] = {
            "evidence_count": len(evidence_context),
            "unsupported_claims": unsupported,
        }

        if unsupported:
            response.validation_status = "partial"
            response.confidence = max(0.3, response.confidence - 0.2)
        else:
            response.validation_status = "validated"
            response.metadata["grounded"] = True

        return response

    @staticmethod
    def detect_unsupported_claims(
        text: str,
        known_facts: list[str],
    ) -> list[str]:
        unsupported: list[str] = []
        sentences = [
            s.strip()
            for s in text.replace("? ", ". ").replace("! ", ". ").split(".")
            if s.strip()
        ]
        for sentence in sentences:
            if len(sentence) > 30:
                is_supported = any(
                    fact.lower() in sentence.lower() for fact in known_facts
                )
                if not is_supported:
                    unsupported.append(sentence)
        return unsupported


@dataclass
class ResponseValidator:
    @staticmethod
    def check_consistency(
        response: CapabilityResponse,
        original_intelligence: dict[str, Any] | None = None,
    ) -> list[str]:
        issues: list[str] = []
        if not original_intelligence:
            return issues

        result = response.structured_result
        if not result:
            issues.append("Response has no structured result")
            return issues

        if "recommendation" in result:
            rec = result["recommendation"]
            orig_recs = original_intelligence.get("recommendations", [])
            if orig_recs and isinstance(rec, str):
                matches = any(str(getattr(r, "action", r)) in rec for r in orig_recs)
                if not matches:
                    issues.append("Recommendation not found in original intelligence")

        return issues

    @staticmethod
    def check_completeness(
        response: CapabilityResponse,
        required_fields: list[str] | None = None,
    ) -> list[str]:
        missing: list[str] = []
        if not required_fields:
            return missing
        for field in required_fields:
            if field not in response.structured_result:
                missing.append(field)
            elif not response.structured_result[field]:
                missing.append(field)
        return missing


@dataclass
class AuditLogEntry:
    entry_id: str = ""
    request_id: str = ""
    capability: str = ""
    prompt: str = ""
    response: str = ""
    model: str = ""
    provider: str = ""
    token_usage: dict = field(default_factory=dict)
    duration_ms: float = 0.0
    validation_status: str = ""
    created_at: str = ""


class AuditLogger:
    def __init__(self):
        self._entries: list[AuditLogEntry] = []

    def log(
        self,
        request_id: str,
        capability: str,
        prompt: str,
        response: ProviderResponse | CapabilityResponse,
        duration_ms: float = 0.0,
    ) -> AuditLogEntry:
        usage = {}
        model = ""
        provider = ""
        response_text = ""
        validation_status = ""

        if isinstance(response, ProviderResponse):
            usage = response.usage
            model = response.model
            response_text = response.content[:2000]
        elif isinstance(response, CapabilityResponse):
            response_text = json.dumps(response.structured_result)[:2000]
            validation_status = response.validation_status
            usage = response.metadata.get("usage", {})
            model = response.metadata.get("model", "")
            provider = response.metadata.get("provider", "")

        entry = AuditLogEntry(
            entry_id=str(uuid.uuid4()),
            request_id=request_id,
            capability=capability,
            prompt=prompt[:1000],
            response=response_text,
            model=model,
            provider=provider,
            token_usage=usage,
            duration_ms=duration_ms,
            validation_status=validation_status,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._entries.append(entry)
        return entry

    def search(
        self, *, capability: str | None = None, limit: int = 100
    ) -> list[AuditLogEntry]:
        results = list(self._entries)
        if capability:
            results = [e for e in results if e.capability == capability]
        return results[:limit]

    def get_stats(self) -> dict:
        total = len(self._entries)
        validated = sum(1 for e in self._entries if e.validation_status == "validated")
        failed = sum(1 for e in self._entries if e.validation_status == "failed")
        return {
            "total_requests": total,
            "validated": validated,
            "failed": failed,
            "unique_capabilities": len(set(e.capability for e in self._entries)),
        }
