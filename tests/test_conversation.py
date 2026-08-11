from migration_intelligence.services.conversation import (
    CitationSupport,
    ConversationManager,
    FollowUpHandler,
)


class TestConversationManager:
    def test_create_session(self):
        mgr = ConversationManager()
        session = mgr.create_session(project_id="p1", persona_id="exec")
        assert session.session_id is not None
        assert session.project_id == "p1"
        assert session.persona_id == "exec"

    def test_get_session(self):
        mgr = ConversationManager()
        session = mgr.create_session()
        retrieved = mgr.get_session(session.session_id)
        assert retrieved is not None
        assert mgr.get_session("nonexistent") is None

    def test_add_turn(self):
        mgr = ConversationManager()
        session = mgr.create_session()
        turn = mgr.add_turn(session.session_id, "user", "Hello")
        assert turn is not None
        assert turn.role == "user"
        assert turn.content == "Hello"

    def test_add_turn_invalid_session(self):
        mgr = ConversationManager()
        turn = mgr.add_turn("invalid", "user", "Hello")
        assert turn is None

    def test_get_history(self):
        mgr = ConversationManager()
        session = mgr.create_session()
        mgr.add_turn(session.session_id, "user", "Q")
        mgr.add_turn(session.session_id, "assistant", "A")
        history = mgr.get_history(session.session_id)
        assert len(history) == 2

    def test_get_context_summary(self):
        mgr = ConversationManager()
        session = mgr.create_session(project_id="p1")
        summary = mgr.get_context_summary(session.session_id)
        assert summary["project_id"] == "p1"
        assert summary["turn_count"] == 0

    def test_update_context(self):
        mgr = ConversationManager()
        session = mgr.create_session()
        result = mgr.update_context(session.session_id, {"key": "value"})
        assert result is True
        assert mgr.get_session(session.session_id).context["key"] == "value"


class TestFollowUpHandler:
    def test_build_context_with_history(self):
        mgr = ConversationManager()
        session = mgr.create_session()
        mgr.add_turn(session.session_id, "user", "What technologies?")
        mgr.add_turn(session.session_id, "assistant", "Python and Java")

        handler = FollowUpHandler(mgr)
        context = handler.build_context_for_follow_up(session.session_id)
        assert "What technologies?" in context
        assert "Python and Java" in context

    def test_empty_history(self):
        mgr = ConversationManager()
        session = mgr.create_session()
        handler = FollowUpHandler(mgr)
        context = handler.build_context_for_follow_up(session.session_id)
        assert context == ""


class TestCitationSupport:
    def test_format_citation(self):
        citation = CitationSupport.format_citation("id1", "Test Doc", 0.95)
        assert citation["source_id"] == "id1"
        assert citation["title"] == "Test Doc"

    def test_build_citation_block(self):
        citations = [
            {"title": "Doc A"},
            {"title": "Doc B"},
        ]
        block = CitationSupport.build_citation_block(citations)
        assert "[1]" in block
        assert "Doc A" in block

    def test_empty_citations(self):
        block = CitationSupport.build_citation_block([])
        assert block == ""
