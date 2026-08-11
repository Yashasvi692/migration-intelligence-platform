import uuid
from unittest.mock import AsyncMock, patch

import pytest
from migration_intelligence.schemas.evidence_package import EvidencePackage
from migration_intelligence.schemas.retrieval import (
    RetrievalContext,
    RetrievalMetadata,
    RetrievalRequest,
)
from migration_intelligence.services.retrieval import (
    build_evidence_package,
    build_retrieval_context,
    deduplicate_candidates,
    execute_retrieval,
    filter_candidates,
    normalize_query,
    rank_candidates,
)


class TestNormalizeQuery:
    def test_preserves_normal_text(self):
        r = RetrievalRequest(query="Java migration")
        result = normalize_query(r)
        assert result.original == "Java migration"
        assert result.normalized == "java migration"

    def test_resolves_aliases(self):
        r = RetrievalRequest(query="py to js")
        result = normalize_query(r)
        assert "python" in result.normalized
        assert "javascript" in result.normalized

    def test_handles_empty_technologies(self):
        r = RetrievalRequest(query="test query")
        result = normalize_query(r)
        assert result.technologies == []


class TestBuildRetrievalContext:
    def test_creates_context_from_request(self):
        r = RetrievalRequest(
            query="test",
            project_id=uuid.uuid4(),
            technologies=["python"],
            migration_objectives=["modernize"],
        )
        ctx = build_retrieval_context(r)
        assert ctx.project_id == r.project_id
        assert ctx.technologies == ["python"]
        assert ctx.migration_objectives == ["modernize"]

    def test_handles_minimal_request(self):
        r = RetrievalRequest(query="test")
        ctx = build_retrieval_context(r)
        assert ctx.project_id is None
        assert ctx.technologies == []


class TestFilterCandidates:
    @pytest.fixture
    def candidates(self):
        from migration_intelligence.schemas.retrieval import CandidateEvidence

        return [
            CandidateEvidence(
                knowledge_item_id=uuid.uuid4(),
                title="Python Migration",
                category="technology",
                relevance_score=5.0,
                confidence=0.9,
                lifecycle_stage="published",
                validation_status="validated",
            ),
            CandidateEvidence(
                knowledge_item_id=uuid.uuid4(),
                title="Java Best Practices",
                category="best_practice",
                relevance_score=2.0,
                confidence=0.5,
                lifecycle_stage="draft",
                validation_status="draft",
            ),
            CandidateEvidence(
                knowledge_item_id=uuid.uuid4(),
                title="Low Relevance Item",
                category="technology",
                relevance_score=0.2,
                confidence=0.1,
                lifecycle_stage="archived",
                validation_status="deprecated",
            ),
        ]

    @pytest.mark.asyncio
    async def test_filters_by_category(self, candidates):
        result = await filter_candidates(None, candidates, category="technology")
        assert len(result) == 2
        assert all(c.category == "technology" for c in result)

    @pytest.mark.asyncio
    async def test_filters_by_min_relevance(self, candidates):
        result = await filter_candidates(None, candidates, min_relevance=1.0)
        assert len(result) == 2
        assert all(c.relevance_score >= 1.0 for c in result)

    @pytest.mark.asyncio
    async def test_filters_by_lifecycle(self, candidates):
        result = await filter_candidates(None, candidates, lifecycle_stage="published")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_no_filter_returns_all(self, candidates):
        result = await filter_candidates(None, candidates)
        assert len(result) == 3


class TestDeduplicateCandidates:
    def test_removes_duplicates(self):
        from migration_intelligence.schemas.retrieval import CandidateEvidence

        id1 = uuid.uuid4()
        id2 = uuid.uuid4()
        candidates = [
            CandidateEvidence(
                knowledge_item_id=id1,
                title="A",
                category="tech",
                relevance_score=5.0,
                confidence=0.9,
            ),
            CandidateEvidence(
                knowledge_item_id=id1,
                title="A",
                category="tech",
                relevance_score=5.0,
                confidence=0.9,
            ),
            CandidateEvidence(
                knowledge_item_id=id2,
                title="B",
                category="tech",
                relevance_score=3.0,
                confidence=0.7,
            ),
        ]

        import asyncio

        result = asyncio.run(deduplicate_candidates(candidates))
        assert len(result) == 2


class TestRankCandidates:
    @pytest.fixture
    def candidates(self):
        from migration_intelligence.schemas.retrieval import CandidateEvidence

        return [
            CandidateEvidence(
                knowledge_item_id=uuid.uuid4(),
                title="Python",
                category="technology",
                relevance_score=5.0,
                confidence=0.9,
            ),
            CandidateEvidence(
                knowledge_item_id=uuid.uuid4(),
                title="Java",
                category="technology",
                relevance_score=3.0,
                confidence=0.7,
            ),
        ]

    @pytest.mark.asyncio
    async def test_ranks_by_relevance(self, candidates):
        ranked = await rank_candidates(candidates)
        assert len(ranked) == 2
        assert ranked[0].rank == 1
        assert ranked[0].relevance_score >= ranked[1].relevance_score

    @pytest.mark.asyncio
    async def test_tech_context_boost(self, candidates):
        ctx = RetrievalContext(technologies=["Python"])
        ranked = await rank_candidates(candidates, ctx)
        python_rank = next(r for r in ranked if r.title == "Python")
        assert python_rank.rank == 1
        assert python_rank.relevance_score > 5.0


class TestBuildEvidencePackage:
    @pytest.mark.asyncio
    async def test_builds_package(self):
        from migration_intelligence.schemas.retrieval import (
            RankedEvidence,
            RetrievalRequest,
        )

        session = AsyncMock()
        session.get = AsyncMock(return_value=None)

        request = RetrievalRequest(query="test")
        ranked = [
            RankedEvidence(
                knowledge_item_id=uuid.uuid4(),
                title="Test Item",
                category="technology",
                relevance_score=5.0,
                confidence=0.9,
                rank=1,
                source="keyword_search",
            )
        ]
        metadata = RetrievalMetadata()

        package = await build_evidence_package(session, request, ranked, metadata)
        assert isinstance(package, EvidencePackage)
        assert package.total_items == 0
        assert package.quality_score >= 0


class TestExecuteRetrieval:
    @pytest.mark.asyncio
    async def test_executes_full_retrieval_pipeline(self):
        session = AsyncMock()
        session.get = AsyncMock(return_value=None)
        session.execute = AsyncMock()
        session.execute.return_value.scalars.return_value.all.return_value = []
        session.execute.return_value.scalar.return_value = 0

        with (
            patch(
                "migration_intelligence.services.retrieval.search_index.search"
            ) as mock_kw,
            patch(
                "migration_intelligence.services.retrieval.semantic_index.search"
            ) as mock_sem,
        ):
            mock_kw.return_value.total = 0
            mock_sem.return_value.total = 0

            from migration_intelligence.schemas.search_index import (
                SearchResults,
            )

            mock_kw.return_value = SearchResults(
                query="test",
                results=[],
                total=0,
                offset=0,
                limit=100,
            )
            from migration_intelligence.schemas.semantic_index import (
                SemanticSearchResults,
            )

            mock_sem.return_value = SemanticSearchResults(
                query="test",
                results=[],
                total=0,
                limit=100,
            )

            request = RetrievalRequest(query="Java to Python migration")
            result = await execute_retrieval(session, request)
            assert isinstance(result, EvidencePackage)
            assert result.total_items == 0
            assert result.retrieval_metadata.candidate_count == 0
