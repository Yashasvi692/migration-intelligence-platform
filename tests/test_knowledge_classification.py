from migration_intelligence.models.knowledge import KnowledgeCategory
from migration_intelligence.services.classifier import (
    CATEGORY_KEYWORDS,
    TAXONOMY_KEYWORDS,
    ClassificationResult,
    classify,
    suggest_categories,
)


def test_classify_technology_text():
    result = classify(
        "Django framework for web applications",
        "Python-based server-side framework for building APIs",
    )
    assert result.suggested_category == KnowledgeCategory.TECHNOLOGY
    assert result.confidence > 0
    assert "framework:django" in result.taxonomy_tags


def test_classify_compatibility_text():
    result = classify(
        "Compatibility check for interdependent framework versions",
        "Version incompatibility and interoperability concerns between dependencies",
    )
    assert result.suggested_category == KnowledgeCategory.COMPATIBILITY
    assert result.confidence > 0


def test_classify_migration_text():
    result = classify(
        "Migrate legacy monolith to microservices on Kubernetes",
    )
    assert result.suggested_category == KnowledgeCategory.MIGRATION
    assert result.confidence > 0
    assert "architectural_style:monolith" in result.taxonomy_tags
    assert "platform:kubernetes" in result.taxonomy_tags


def test_classify_operational_text():
    result = classify(
        "Deployment monitoring and scaling configuration for production",
    )
    assert result.suggested_category == KnowledgeCategory.OPERATIONAL
    assert result.confidence > 0


def test_classify_best_practice_text():
    result = classify(
        "Recommended approach for microservice design patterns",
    )
    assert result.suggested_category == KnowledgeCategory.BEST_PRACTICE
    assert result.confidence > 0


def test_classify_risk_text():
    result = classify(
        "Security vulnerability risk assessment for cloud migration",
    )
    assert result.suggested_category == KnowledgeCategory.RISK
    assert result.confidence > 0


def test_classify_empty_text_returns_technology_default():
    result = classify("")
    assert result.suggested_category == KnowledgeCategory.TECHNOLOGY
    assert result.confidence == 0.0
    assert result.taxonomy_tags == []


def test_classify_no_description():
    result = classify("Migrate Spring Boot app to AWS EKS")
    assert result.suggested_category == KnowledgeCategory.MIGRATION
    assert "framework:spring" in result.taxonomy_tags
    assert "platform:aws" in result.taxonomy_tags


def test_suggest_categories_returns_ranked_list():
    scored = suggest_categories("Migrate Django monolith to AWS cloud with PostgreSQL")
    assert len(scored) >= 1
    for cat, score in scored:
        assert isinstance(cat, KnowledgeCategory)
        assert isinstance(score, float)
        assert 0 < score <= 1.0


def test_suggest_categories_empty_text():
    scored = suggest_categories("")
    assert scored == []


def test_taxonomy_tags_include_multi_dimension():
    result = classify("Migrating Java Spring Boot app from Oracle to PostgreSQL on AWS")
    tags = result.taxonomy_tags
    tag_set = set(tags)
    assert len(tags) >= 4
    assert "programming_language:java" in tag_set
    assert "platform:aws" in tag_set
    assert "database:postgresql" in tag_set or "database:oracle" in tag_set


def test_taxonomy_tags_deduplicated():
    result = classify("Python Django migration to Python FastAPI")
    tags = result.taxonomy_tags
    python_count = sum(1 for t in tags if t == "programming_language:python")
    assert python_count == 1


def test_category_keywords_configurable():
    original = dict(CATEGORY_KEYWORDS)
    try:
        CATEGORY_KEYWORDS[KnowledgeCategory.TECHNOLOGY] = ["custom"]
        result = classify("custom platform migration")
        assert result.suggested_category == KnowledgeCategory.TECHNOLOGY
    finally:
        CATEGORY_KEYWORDS.clear()
        CATEGORY_KEYWORDS.update(original)


def test_taxonomy_keywords_configurable():
    original = dict(TAXONOMY_KEYWORDS)
    try:
        TAXONOMY_KEYWORDS["custom_dimension"] = ["customtag"]
        result = classify("customtag platform")
        assert "custom_dimension:customtag" in result.taxonomy_tags
    finally:
        TAXONOMY_KEYWORDS.clear()
        TAXONOMY_KEYWORDS.update(original)


def test_classify_alternatives_populated():
    result = classify(
        "Migrate database from Oracle to PostgreSQL with security considerations"
    )
    assert len(result.alternatives) > 0
    for alt_cat, alt_conf in result.alternatives:
        assert isinstance(alt_cat, KnowledgeCategory)
        assert isinstance(alt_conf, float)


def test_classification_result_dataclass():
    result = ClassificationResult(
        suggested_category=KnowledgeCategory.TECHNOLOGY,
        confidence=0.8,
        alternatives=[(KnowledgeCategory.MIGRATION, 0.5)],
        taxonomy_tags=["platform:aws"],
    )
    assert result.suggested_category == KnowledgeCategory.TECHNOLOGY
    assert result.confidence == 0.8
    assert len(result.alternatives) == 1
    assert result.taxonomy_tags == ["platform:aws"]
