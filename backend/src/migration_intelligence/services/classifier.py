from __future__ import annotations

import re
from dataclasses import dataclass, field

from migration_intelligence.models.knowledge import KnowledgeCategory


@dataclass
class ClassificationResult:
    suggested_category: KnowledgeCategory
    confidence: float
    alternatives: list[tuple[KnowledgeCategory, float]] = field(default_factory=list)
    taxonomy_tags: list[str] = field(default_factory=list)


CATEGORY_KEYWORDS: dict[KnowledgeCategory, list[str]] = {
    KnowledgeCategory.TECHNOLOGY: [
        "technology",
        "platform",
        "framework",
        "library",
        "tool",
        "language",
        "runtime",
        "database",
        "server",
        "middleware",
        "api",
        "sdk",
    ],
    KnowledgeCategory.COMPATIBILITY: [
        "compatible",
        "compatibility",
        "incompatible",
        "version",
        "migration path",
        "interoperability",
        "dependency",
        "support",
        "works with",
        "integration",
    ],
    KnowledgeCategory.MIGRATION: [
        "migration",
        "upgrade",
        "migrate",
        "upgrading",
        "migration pattern",
        "migration strategy",
        "cutover",
        "rollback",
        "transition",
        "rehost",
        "replatform",
        "refactor",
    ],
    KnowledgeCategory.OPERATIONAL: [
        "operational",
        "deploy",
        "deployment",
        "monitoring",
        "runtime",
        "scaling",
        "performance",
        "configuration",
        "backup",
        "recovery",
        "incident",
        "maintenance",
    ],
    KnowledgeCategory.BEST_PRACTICE: [
        "best practice",
        "recommendation",
        "guideline",
        "standard",
        "pattern",
        "approach",
        "should",
        "design pattern",
        "anti-pattern",
        "architecture pattern",
    ],
    KnowledgeCategory.RISK: [
        "risk",
        "failure",
        "issue",
        "problem",
        "concern",
        "limitation",
        "challenge",
        "blocker",
        "pitfall",
        "vulnerability",
        "security",
    ],
}

TAXONOMY_KEYWORDS: dict[str, list[str]] = {
    "framework": [
        "spring",
        "django",
        "fastapi",
        "react",
        "angular",
        "vue",
        "express",
        "flask",
        "rails",
        "laravel",
        "asp.net",
    ],
    "platform": [
        "aws",
        "azure",
        "gcp",
        "kubernetes",
        "openshift",
        "cloud",
        "docker",
        "vmware",
        "linux",
        "windows",
        "unix",
    ],
    "programming_language": [
        "python",
        "java",
        "javascript",
        "typescript",
        "go",
        "rust",
        "c#",
        "c++",
        "ruby",
        "php",
        "scala",
        "kotlin",
    ],
    "database": [
        "postgresql",
        "mysql",
        "mongodb",
        "oracle",
        "sql server",
        "redis",
        "elasticsearch",
        "cassandra",
        "dynamodb",
    ],
    "migration_domain": [
        "cloud migration",
        "application migration",
        "database migration",
        "data migration",
        "platform migration",
        "infrastructure migration",
    ],
    "architectural_style": [
        "microservice",
        "monolith",
        "event-driven",
        "serverless",
        "layered",
        "hexagonal",
        "cQRS",
        "soa",
    ],
}


def _score_text(text: str, keywords: list[str]) -> float:
    if not text:
        return 0.0
    lower = text.lower()
    matches = sum(1 for kw in keywords if re.search(re.escape(kw), lower))
    if matches == 0:
        return 0.0
    return min(matches / 3.0, 1.0)


def suggest_categories(
    title: str, description: str | None = None
) -> list[tuple[KnowledgeCategory, float]]:
    text = title
    if description:
        text = f"{title} {description}"

    scores: list[tuple[KnowledgeCategory, float]] = []
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = _score_text(text, keywords)
        if score > 0:
            scores.append((category, score))

    scores.sort(key=lambda x: x[1], reverse=True)
    return scores


def classify(title: str, description: str | None = None) -> ClassificationResult:
    text = title
    if description:
        text = f"{title} {description}"

    scored = suggest_categories(title, description)

    if not scored:
        return ClassificationResult(
            suggested_category=KnowledgeCategory.TECHNOLOGY,
            confidence=0.0,
            taxonomy_tags=_extract_taxonomy_tags(text),
        )

    best = scored[0]
    alternatives = scored[1:] if len(scored) > 1 else []
    taxonomy_tags = _extract_taxonomy_tags(text)

    return ClassificationResult(
        suggested_category=best[0],
        confidence=best[1],
        alternatives=alternatives,
        taxonomy_tags=taxonomy_tags,
    )


def _extract_taxonomy_tags(text: str) -> list[str]:
    if not text:
        return []
    lower = text.lower()
    tags: list[str] = []
    for dimension, keywords in TAXONOMY_KEYWORDS.items():
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", lower):
                tags.append(f"{dimension}:{kw}")
    return sorted(set(tags))
