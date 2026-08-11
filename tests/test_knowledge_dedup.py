import pytest
from migration_intelligence.models.knowledge import (
    KnowledgeCategory,
    KnowledgeEmbedding,
    KnowledgeItem,
    KnowledgeSearchIndex,
    LifecycleStage,
    ValidationStatus,
)
from migration_intelligence.schemas.knowledge import KnowledgeItemCreate
from migration_intelligence.services.knowledge_dedup import (
    _compute_similarity,
    _jaccard_similarity,
    _tokenize,
    find_duplicates,
    generate_merge_suggestions,
)
from sqlalchemy import delete


@pytest.fixture(autouse=True)
async def clean_db(db_session):
    await db_session.execute(delete(KnowledgeSearchIndex))
    await db_session.execute(delete(KnowledgeEmbedding))
    await db_session.execute(delete(KnowledgeItem))
    await db_session.commit()


@pytest.fixture
async def item_a(db_session):
    data = KnowledgeItemCreate(
        title="Spring Boot Dependency Analysis",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Analysis of Spring Boot dependencies for migration",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.fixture
async def item_b_duplicate(db_session):
    data = KnowledgeItemCreate(
        title="Spring Boot Dependency Analysis",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Analysis of Spring Boot dependencies for migration",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.fixture
async def item_c_different(db_session):
    data = KnowledgeItemCreate(
        title="Java Memory Management",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Garbage collection tuning for Java applications",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.fixture
async def item_d_similar_title(db_session):
    data = KnowledgeItemCreate(
        title="Spring Boot Dependency Check",
        knowledge_category=KnowledgeCategory.TECHNOLOGY,
        description="Checking Spring Boot library dependencies before migration",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.fixture
async def item_e_diff_category(db_session):
    data = KnowledgeItemCreate(
        title="Spring Boot Dependency Analysis",
        knowledge_category=KnowledgeCategory.MIGRATION,
        description="Analysis of Spring Boot dependencies for migration",
        lifecycle_stage=LifecycleStage.OBSERVED,
        validation_status=ValidationStatus.DRAFT,
    )
    item = KnowledgeItem(**data.model_dump())
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


class TestTokenize:
    def test_tokenize_splits_and_lowers(self):
        tokens = _tokenize("Spring Boot Dependency Analysis")
        assert tokens == {"spring", "boot", "dependency", "analysis"}

    def test_tokenize_empty_string(self):
        tokens = _tokenize("")
        assert tokens == set()

    def test_tokenize_handles_multiple_spaces(self):
        tokens = _tokenize("Spring   Boot")
        assert tokens == {"spring", "boot"}


class TestJaccardSimilarity:
    def test_identical_sets(self):
        sim = _jaccard_similarity({"a", "b"}, {"a", "b"})
        assert sim == 1.0

    def test_disjoint_sets(self):
        sim = _jaccard_similarity({"a"}, {"b"})
        assert sim == 0.0

    def test_partial_overlap(self):
        sim = _jaccard_similarity({"a", "b", "c"}, {"c", "d", "e"})
        assert sim == pytest.approx(1 / 5)

    def test_both_empty(self):
        sim = _jaccard_similarity(set(), set())
        assert sim == 0.0


class TestComputeSimilarity:
    def test_exact_duplicate(self, item_a, item_b_duplicate):
        score, fields = _compute_similarity(item_a, item_b_duplicate)
        assert score > 0.7
        assert "title" in fields
        assert "description" in fields

    def test_different_items(self, item_a, item_c_different):
        score, fields = _compute_similarity(item_a, item_c_different)
        assert score < 0.5
        assert "title" not in fields

    def test_similar_title(self, item_a, item_d_similar_title):
        score, fields = _compute_similarity(item_a, item_d_similar_title)
        assert score > 0.0
        assert "title" in fields

    def test_same_title_diff_category(self, item_a, item_e_diff_category):
        score, fields = _compute_similarity(item_a, item_e_diff_category)
        assert score < 1.0
        assert "title" in fields
        assert "knowledge_category" not in fields

    def test_with_search_index_content(self, db_session, item_a, item_b_duplicate):
        idx_a = KnowledgeSearchIndex(
            knowledge_item_id=item_a.id,
            content_text="spring boot dependency analysis spring boot migration",
            title=item_a.title,
        )
        idx_b = KnowledgeSearchIndex(
            knowledge_item_id=item_b_duplicate.id,
            content_text="spring boot dependency analysis spring boot migration",
            title=item_b_duplicate.title,
        )
        db_session.add_all([idx_a, idx_b])
        score, fields = _compute_similarity(item_a, item_b_duplicate, idx_a, idx_b)
        assert "content" in fields

    def test_threshold_below(self, item_a, item_c_different):
        score, fields = _compute_similarity(item_a, item_c_different)
        assert score < 0.7


class TestFindDuplicates:
    async def test_finds_exact_duplicate(self, db_session, item_a, item_b_duplicate):
        results = await find_duplicates(db_session, threshold=0.7)
        item_ids = {r.knowledge_item_id for r in results}
        assert item_a.id in item_ids
        assert item_b_duplicate.id in item_ids

    async def test_excludes_different_item(
        self, db_session, item_a, item_b_duplicate, item_c_different
    ):
        results = await find_duplicates(db_session, threshold=0.7)
        for result in results:
            for match in result.matches:
                assert match.knowledge_item_id != item_c_different.id

    async def test_find_for_single_item(self, db_session, item_a, item_b_duplicate):
        results = await find_duplicates(db_session, item_a.id, threshold=0.7)
        assert len(results) == 1
        assert results[0].knowledge_item_id == item_a.id
        assert any(
            m.knowledge_item_id == item_b_duplicate.id for m in results[0].matches
        )

    async def test_no_results_when_no_duplicates(self, db_session, item_a):
        results = await find_duplicates(db_session, threshold=0.9)
        assert len(results) == 0

    async def test_high_threshold_filters(
        self, db_session, item_a, item_d_similar_title
    ):
        results = await find_duplicates(db_session, threshold=0.9)
        for result in results:
            for match in result.matches:
                assert match.similarity_score >= 0.9

    async def test_returns_nonexistent_item_empty(self, db_session):
        import uuid

        results = await find_duplicates(db_session, uuid.uuid4(), threshold=0.7)
        assert results == []

    async def test_handles_empty_database(self, db_session):
        results = await find_duplicates(db_session, threshold=0.7)
        assert results == []


class TestMergeSuggestions:
    async def test_generates_suggestions(self, db_session, item_a, item_b_duplicate):
        duplicates = await find_duplicates(db_session, threshold=0.7)
        suggestions = await generate_merge_suggestions(duplicates)
        assert len(suggestions) >= 1
        suggestion = suggestions[0]
        assert suggestion.source_item_id in (item_a.id, item_b_duplicate.id)
        assert suggestion.target_item_id in (item_a.id, item_b_duplicate.id)
        assert suggestion.source_item_id != suggestion.target_item_id
        assert suggestion.recommended_action == "review_and_merge"
        assert suggestion.similarity_score >= 0.7

    async def test_no_duplicates_no_suggestions(self, db_session):
        duplicates = await find_duplicates(db_session, threshold=0.9)
        suggestions = await generate_merge_suggestions(duplicates)
        assert suggestions == []

    async def test_suggestions_sorted_by_score(
        self, db_session, item_a, item_b_duplicate, item_d_similar_title
    ):
        duplicates = await find_duplicates(db_session, threshold=0.5)
        suggestions = await generate_merge_suggestions(duplicates)
        scores = [s.similarity_score for s in suggestions]
        assert scores == sorted(scores, reverse=True)
