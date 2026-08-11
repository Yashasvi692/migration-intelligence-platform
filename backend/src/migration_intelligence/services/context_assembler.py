from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from migration_intelligence.core.logging import get_logger
from migration_intelligence.services.persona_adaptation import PersonaRegistry

logger = get_logger(__name__)

_PLACEHOLDER_VALUES = {"", "undefined", "n/a", "na", "null", "none", "-", "unknown"}
_PLACEHOLDER_LOWER = {v.lower() for v in _PLACEHOLDER_VALUES}

_SEVERITY_RANK = {
    "critical": 5,
    "blocker": 5,
    "high": 4,
    "major": 4,
    "medium": 3,
    "moderate": 3,
    "low": 2,
    "minor": 2,
    "info": 1,
    "informational": 1,
    "unknown": 0,
}

_CONFIDENCE_RANK = {
    "verified": 3,
    "high": 3,
    "medium": 2,
    "moderate": 2,
    "low": 1,
    "unknown": 0,
    "exploratory": 0,
}

_NUMERIC_CONFIDENCE = {
    "verified": 1.0,
    "high": 0.9,
    "medium": 0.6,
    "low": 0.3,
    "unknown": 0.0,
    "exploratory": 0.1,
}

_STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "but",
    "if",
    "then",
    "else",
    "for",
    "of",
    "to",
    "in",
    "on",
    "with",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "do",
    "does",
    "did",
    "have",
    "has",
    "had",
    "will",
    "would",
    "should",
    "can",
    "could",
    "may",
    "might",
    "must",
    "what",
    "when",
    "where",
    "which",
    "who",
    "whom",
    "how",
    "why",
    "this",
    "that",
    "these",
    "those",
    "there",
    "here",
    "it",
    "its",
    "them",
    "they",
    "we",
    "you",
    "your",
    "our",
    "i",
    "me",
    "my",
    "about",
    "into",
    "from",
    "than",
    "so",
    "as",
    "not",
    "no",
    "yes",
    "please",
    "tell",
    "me",
    "help",
    "explain",
    "summarize",
    "list",
    "give",
    "show",
    "the",
    "migration",
    "project",
    "analysis",
    "assistant",
}

_HIGH_SEVERITY = {"critical", "blocker", "high", "major"}

_CITATION_PREFIXES = {
    "finding": "F",
    "recommendation": "R",
    "evidence": "E",
    "knowledge": "K",
    "risk": "L",
}


@dataclass
class AssembledContext:
    system_prompt: str = ""
    citations: list[dict] = field(default_factory=list)
    citation_map: dict[str, dict] = field(default_factory=dict)


def clean_value(value: Any) -> str | None:
    """Return a cleaned string, or None for missing/placeholder values."""
    if value is None:
        return None
    if isinstance(value, bool):
        return str(value).lower()
    text = str(value).strip()
    if not text or text.lower() in _PLACEHOLDER_LOWER:
        return None
    return text


def _json_list(raw: str | None) -> list[dict]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return []
    if isinstance(parsed, list):
        return [p for p in parsed if isinstance(p, dict)]
    if isinstance(parsed, dict):
        return [parsed]
    return []


def _first_clean(item: dict, keys: Iterable[str]) -> str | None:
    for key in keys:
        value = clean_value(item.get(key))
        if value is not None:
            return value
    return None


def _severity_score(item: dict) -> int:
    label = _first_clean(item, ("severity", "impact", "priority"))
    if label is None:
        conf = _first_clean(item, ("confidence",))
        return _CONFIDENCE_RANK.get((conf or "").lower(), 0)
    return _SEVERITY_RANK.get(label.lower(), 0)


def _confidence_score(item: dict) -> int:
    label = _first_clean(item, ("confidence",))
    return _CONFIDENCE_RANK.get((label or "").lower(), 0)


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9][a-z0-9+.#-]*", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def _relevance(query_tokens: set[str], text: str) -> float:
    if not query_tokens or not text:
        return 0.0
    haystack = _tokenize(text)
    if not haystack:
        return 0.0
    hits = query_tokens & haystack
    return len(hits) / len(query_tokens)


def _severity_label(item: dict) -> str:
    return (_first_clean(item, ("severity", "impact")) or "").lower()


def _is_high_severity(item: dict) -> bool:
    return _severity_label(item) in _HIGH_SEVERITY


def _sort_items(items: list[dict], query_tokens: set[str]) -> list[dict]:
    scored = []
    for item in items:
        blob = " ".join(
            str(item.get(k, ""))
            for k in (
                "description",
                "action",
                "title",
                "rationale",
                "category",
                "expected_benefit",
                "mitigation",
                "tags",
            )
        )
        relevance = _relevance(query_tokens, blob)
        importance = max(_severity_score(item), _confidence_score(item))
        scored.append((item, relevance, importance))
    scored.sort(key=lambda t: (t[1], t[2]), reverse=True)
    return [item for item, _rel, _imp in scored]


class ContextAssembler:
    """Ranks and caps project data for the conversation system prompt.

    The assembler owns prompt-quality concerns only: it cleans placeholder
    values, ranks information by relevance to the user question, caps each
    section, filters low-confidence technology discoveries, adapts to the
    selected persona, and produces a citation registry the model may
    reference in its answer.
    """

    _VIEWS = (
        "project_view",
        "technology_view",
        "dependency_view",
        "architecture_view",
        "configuration_view",
        "infrastructure_view",
        "version_view",
    )

    def __init__(
        self,
        persona_id: str = "general",
        *,
        min_technology_confidence: float | None = None,
        caps: dict[str, int] | None = None,
    ) -> None:
        self.persona_id = persona_id
        raw_threshold = os.getenv("LLM_MIN_TECHNOLOGY_CONFIDENCE", "0.5")
        try:
            self.min_technology_confidence = (
                min_technology_confidence
                if min_technology_confidence is not None
                else float(raw_threshold)
            )
        except ValueError:
            self.min_technology_confidence = 0.5
        default_caps = {
            "findings": 5,
            "recommendations": 5,
            "evidence": 5,
            "risks": 5,
            "knowledge": 5,
        }
        self.caps = {**default_caps, **(caps or {})}
        self._persona_registry = PersonaRegistry()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def assemble(
        self,
        *,
        project,
        context,
        intelligence,
        knowledge_items: list,
        user_question: str,
    ) -> AssembledContext:
        query_tokens = _tokenize(user_question or "")
        sections: list[str] = []
        citation_map: dict[str, dict] = {}
        citations: list[dict] = []

        sections.append(
            self._build_role_instructions(self._persona_for(self.persona_id))
        )

        project_block = self._build_project_section(project)
        if project_block:
            sections.append(project_block)

        tech_block = self._build_technology_section(project=project, context=context)
        if tech_block:
            sections.append(tech_block)

        data = self._collect_intelligence(intelligence)
        prioritized = self._collect_prioritized(
            data=data,
            query_tokens=query_tokens,
            citations=citations,
            citation_map=citation_map,
        )
        sections.extend(prioritized)

        knowledge_block = self._build_knowledge_section(
            knowledge_items, query_tokens, citations, citation_map
        )
        if knowledge_block:
            sections.append(knowledge_block)

        sections.append(self._build_response_instructions())

        system_prompt = "\n\n".join(s for s in sections if s)
        return AssembledContext(
            system_prompt=system_prompt,
            citations=citations,
            citation_map=citation_map,
        )

    # ------------------------------------------------------------------ #
    # Prompt sections
    # ------------------------------------------------------------------ #
    def _persona_for(self, persona_id: str) -> dict:
        aliases = {
            "exec": "exec",
            "executive": "exec",
            "arch": "arch",
            "architect": "arch",
            "dev": "dev",
            "developer": "dev",
            "pm": "pm",
            "manager": "pm",
            "project manager": "pm",
        }
        key = aliases.get((persona_id or "").strip().lower(), "general")
        persona = self._persona_registry.get(key)
        if persona is None:
            return {"persona_id": persona_id, "name": "General"}
        return {
            "persona_id": key,
            "name": persona.profile.name,
            "technical_expertise": persona.technical_expertise,
            "information_priorities": persona.information_priorities,
            "communication": persona.communication_preferences,
            "adaptation": persona.adaptation_preferences,
        }

    def _build_role_instructions(self, persona: dict) -> str:
        persona_name = persona.get("name", "General")
        lines = [
            "You are a senior migration architect AI assistant for the "
            "Migration Intelligence Platform.",
            "You help users understand their software migration project by "
            "answering questions based exclusively on the supplied project data.",
            f"You are currently assisting the {persona_name} persona.",
        ]
        priorities = persona.get("information_priorities") or []
        if priorities:
            lines.append("Information priorities: " + ", ".join(priorities) + ".")
        expertise = persona.get("technical_expertise")
        if expertise == "low":
            lines.append(
                "The audience is non-technical: emphasize business impact, "
                "cost, ROI, and high-level outcomes. Avoid jargon."
            )
        elif expertise == "medium":
            lines.append(
                "The audience is technically literate but not deep in code: "
                "balance technical detail with timeline, risk, and effort."
            )
        else:
            lines.append(
                "The audience is highly technical: provide implementation "
                "detail and architectural depth where relevant."
            )
        return "\n".join(lines)

    def _build_project_section(self, project) -> str | None:
        if project is None:
            return None
        lines = ["=== PROJECT INFORMATION ==="]
        name = clean_value(getattr(project, "name", None))
        if name:
            lines.append(f"Name: {name}")
        objective = clean_value(getattr(project, "objective", None))
        if objective:
            lines.append(f"Objective: {objective}")

        src_tech = clean_value(getattr(project, "current_technology", None))
        src_ver = clean_value(getattr(project, "current_version", None))
        tgt_tech = clean_value(getattr(project, "target_technology", None))
        tgt_ver = clean_value(getattr(project, "target_version", None))
        migration_parts: list[str] = []
        if src_tech:
            migration_parts.append(f"{src_tech} {src_ver or ''}".strip())
        if tgt_tech:
            migration_parts.append(f"{tgt_tech} {tgt_ver or ''}".strip())
        if migration_parts:
            lines.append("Migration: " + " -> ".join(migration_parts))

        status = clean_value(getattr(project, "status", None))
        if status:
            lines.append(f"Status: {status}")
        priority = getattr(project, "priority", None)
        if priority is not None:
            try:
                lines.append(f"Priority: {int(priority)}/5")
            except (TypeError, ValueError):
                pass
        return "\n".join(lines)

    def _build_technology_section(self, *, project, context) -> str | None:
        established: list[str] = []
        possible: list[dict] = []

        if project is not None:
            for tech in (
                getattr(project, "current_technology", None),
                getattr(project, "target_technology", None),
            ):
                if clean_value(tech):
                    established.append(str(tech))

        tech_view = _json_list(getattr(context, "technology_view", None))
        for entry in tech_view:
            name = _first_clean(entry, ("technology_name", "name", "canonical_name"))
            if name is None:
                continue
            confidence_label = (
                _first_clean(entry, ("confidence",)) or "unknown"
            ).lower()
            numeric = float(_NUMERIC_CONFIDENCE.get(confidence_label, 0.0))
            if numeric >= self.min_technology_confidence:
                established.append(name)
            else:
                possible.append({"name": name, "confidence": confidence_label})

        if not established and not possible:
            return None

        lines = ["=== TECHNOLOGIES ==="]
        if established:
            unique: list[str] = []
            for name in established:
                if name not in unique:
                    unique.append(name)
            lines.append("Established: " + ", ".join(unique))
        if possible:
            lines.append("Possible discoveries requiring validation:")
            for p in possible:
                lines.append(f"- {p['name']} (confidence {p['confidence']})")
        return "\n".join(lines)

    def _collect_intelligence(self, intelligence) -> dict[str, Any]:
        if intelligence is None:
            return {
                "findings": [],
                "recommendations": [],
                "risk_assessment": [],
                "alternative_analysis": [],
                "supporting_evidence": [],
                "confidence_level": None,
            }
        evidence_raw = getattr(intelligence, "supporting_evidence", None)
        evidence_items: list[dict] = []
        if evidence_raw:
            parsed = _json_list(evidence_raw)
            if parsed and isinstance(parsed[0], dict) and "items" in parsed[0]:
                evidence_items = [p for p in parsed[0]["items"] if isinstance(p, dict)]
            else:
                evidence_items = parsed
        return {
            "findings": _json_list(getattr(intelligence, "findings", None)),
            "recommendations": _json_list(
                getattr(intelligence, "recommendations", None)
            ),
            "risk_assessment": _json_list(
                getattr(intelligence, "risk_assessment", None)
            ),
            "alternative_analysis": _json_list(
                getattr(intelligence, "alternative_analysis", None)
            ),
            "supporting_evidence": evidence_items,
            "confidence_level": clean_value(
                getattr(intelligence, "confidence_level", None)
            ),
        }

    def _register(
        self,
        citations: list[dict],
        citation_map: dict[str, dict],
        *,
        kind: str,
        citation_id: str,
        source_id: str,
        title: str,
    ) -> None:
        entry = {
            "citation_id": citation_id,
            "kind": kind,
            "source_id": source_id,
            "title": title,
        }
        citations.append(entry)
        citation_map[citation_id] = entry

    def _collect_prioritized(
        self,
        *,
        data: dict[str, Any],
        query_tokens: set[str],
        citations: list[dict],
        citation_map: dict[str, dict],
    ) -> list[str]:
        sections: list[str] = []

        rec_items = _sort_items(data["recommendations"], query_tokens)
        rec_cap = self.caps["recommendations"]
        if rec_items:
            lines = ["=== RECOMMENDATIONS ==="]
            for idx, item in enumerate(rec_items[:rec_cap], start=1):
                cid = f"R-{idx:03d}"
                action = clean_value(item.get("action")) or "Untitled recommendation"
                confidence = clean_value(item.get("confidence"))
                source_id = clean_value(item.get("recommendation_id")) or cid
                label = f"Recommendation {cid}"
                if confidence:
                    label += f" (confidence: {confidence})"
                lines.append(f"- {label}: {action}")
                rationale = clean_value(item.get("rationale"))
                if rationale:
                    lines.append(f"  Rationale: {rationale}")
                self._register(
                    citations,
                    citation_map,
                    kind="recommendation",
                    citation_id=cid,
                    source_id=source_id,
                    title=action,
                )
            sections.append("\n".join(lines))

        findings = _sort_items(data["findings"], query_tokens)
        high_findings = [f for f in findings if _is_high_severity(f)]
        if high_findings:
            lines = ["=== HIGH SEVERITY FINDINGS ==="]
            for idx, item in enumerate(high_findings[:5], start=1):
                cid = f"F-{idx:03d}"
                desc = clean_value(item.get("description")) or "Untitled finding"
                severity = _first_clean(item, ("severity", "impact"))
                label = f"Finding {cid}"
                if severity:
                    label += f" (severity: {severity})"
                lines.append(f"- {label}: {desc}")
                self._register(
                    citations,
                    citation_map,
                    kind="finding",
                    citation_id=cid,
                    source_id=clean_value(item.get("finding_id")) or cid,
                    title=desc,
                )
            sections.append("\n".join(lines))

        evidence = _sort_items(data["supporting_evidence"], query_tokens)
        high_evidence = [
            e for e in evidence if float(e.get("confidence") or 0.0) >= 0.7
        ]
        if high_evidence:
            lines = ["=== EVIDENCE ==="]
            for idx, item in enumerate(high_evidence[:5], start=1):
                cid = f"E-{idx:03d}"
                title = clean_value(item.get("title")) or "Untitled evidence"
                conf = item.get("confidence")
                label = f"Evidence {cid}"
                if conf is not None:
                    try:
                        label += f" (confidence: {float(conf):.2f})"
                    except (TypeError, ValueError):
                        pass
                lines.append(f"- {label}: {title}")
                source = clean_value(item.get("knowledge_item_id")) or cid
                self._register(
                    citations,
                    citation_map,
                    kind="evidence",
                    citation_id=cid,
                    source_id=str(source),
                    title=title,
                )
            sections.append("\n".join(lines))

        risks = _sort_items(data["risk_assessment"], query_tokens)
        risk_cap = self.caps["risks"]
        if risks:
            lines = ["=== RISK ASSESSMENTS ==="]
            for idx, item in enumerate(risks[:risk_cap], start=1):
                cid = f"L-{idx:03d}"
                desc = clean_value(item.get("description")) or "Untitled risk"
                impact = clean_value(item.get("impact"))
                likelihood = clean_value(item.get("likelihood"))
                label = f"Risk {cid}"
                if impact:
                    label += f" (impact: {impact})"
                if likelihood:
                    label += f", likelihood: {likelihood}"
                lines.append(f"- {label}: {desc}")
                mitigation = clean_value(item.get("mitigation"))
                if mitigation:
                    lines.append(f"  Mitigation: {mitigation}")
                self._register(
                    citations,
                    citation_map,
                    kind="risk",
                    citation_id=cid,
                    source_id=clean_value(item.get("risk_id")) or cid,
                    title=desc,
                )
            sections.append("\n".join(lines))

        remaining = [f for f in findings if not _is_high_severity(f)]
        if remaining:
            lines = ["=== OTHER FINDINGS ==="]
            for idx, item in enumerate(remaining[: self.caps["findings"]], start=1):
                cid = f"F-{len(high_findings) + idx:03d}"
                desc = clean_value(item.get("description")) or "Untitled finding"
                lines.append(f"- Finding {cid}: {desc}")
                self._register(
                    citations,
                    citation_map,
                    kind="finding",
                    citation_id=cid,
                    source_id=clean_value(item.get("finding_id")) or cid,
                    title=desc,
                )
            sections.append("\n".join(lines))

        return sections

    def _build_knowledge_section(
        self,
        knowledge_items: list,
        query_tokens: set[str],
        citations: list[dict],
        citation_map: dict[str, dict],
    ) -> str | None:
        if not knowledge_items:
            return None
        ranked = _sort_items(
            [
                {
                    "description": getattr(k, "title", "") or "",
                    "title": getattr(k, "title", "") or "",
                    "category": getattr(k, "knowledge_category", None),
                    "confidence": getattr(k, "confidence_score", None),
                    "validation_status": getattr(k, "validation_status", None),
                    "_item": k,
                }
                for k in knowledge_items
            ],
            query_tokens,
        )
        cap = self.caps["knowledge"]
        lines = ["=== KNOWLEDGE ITEMS ==="]
        for idx, entry in enumerate(ranked[:cap], start=1):
            cid = f"K-{idx:03d}"
            title = clean_value(entry.get("title")) or "Untitled knowledge"
            category = clean_value(entry.get("category"))
            conf = entry.get("confidence")
            status = clean_value(entry.get("validation_status"))
            label = f"Knowledge {cid}"
            meta: list[str] = []
            if category:
                meta.append(f"category: {category}")
            if conf is not None:
                try:
                    meta.append(f"confidence: {float(conf):.2f}")
                except (TypeError, ValueError):
                    if clean_value(conf):
                        meta.append(f"confidence: {conf}")
            if status:
                meta.append(f"validation: {status}")
            if meta:
                label += " (" + ", ".join(meta) + ")"
            lines.append(f"- {label}: {title}")
            item = entry.get("_item")
            source_id = str(getattr(item, "id", "")) or cid
            self._register(
                citations,
                citation_map,
                kind="knowledge",
                citation_id=cid,
                source_id=source_id,
                title=title,
            )
        return "\n".join(lines)

    def _build_response_instructions(self) -> str:
        return "\n".join(
            [
                "=== INSTRUCTIONS ===",
                "1. Answer only from the supplied project data. Never invent "
                "findings, recommendations, evidence, or technologies.",
                "2. When the requested information is not available in the data, "
                "state clearly that it is unavailable and suggest what analysis "
                "or evidence would help.",
                "3. Cite sources using their identifiers inline, for example "
                '"Recommendation R-001", "Finding F-004", "Evidence E-002", '
                'or "Knowledge K-010". Only cite identifiers that appear in the '
                "context.",
                "4. Prefer concise, engineering-grade answers. Use markdown "
                "headings, bullets, and tables when comparing technologies.",
                "5. Prefer this structure when it fits the question: Summary, "
                "Technical Analysis, Risks, Recommendations, Evidence, Next Steps.",
                "6. Avoid large paragraphs. Use bullets for lists.",
                "7. Use the conversation history for continuity. Do not repeat "
                "explanations already provided earlier in the conversation unless "
                "it is necessary for clarity.",
            ]
        )


def extract_citations(content: str, citation_map: dict[str, dict]) -> list[dict]:
    """Return citation entries referenced by the model in ``content``.

    Only identifiers that were present in the assembled context are returned,
    preserving order of first appearance.
    """
    if not content or not citation_map:
        return []
    pattern = re.compile(r"(?:\b[A-Za-z]+)?\s*(?:\[)?(F|R|E|K|L)-(\d{3})(?:\])?")
    result: list[dict] = []
    seen: set[str] = set()
    for match in pattern.finditer(content):
        cid = f"{match.group(1)}-{match.group(2)}"
        if cid in citation_map and cid not in seen:
            seen.add(cid)
            entry = dict(citation_map[cid])
            entry["relevance"] = 1.0
            result.append(entry)
    return result
