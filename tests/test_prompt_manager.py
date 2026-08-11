from migration_intelligence.schemas.prompt import PromptTemplate
from migration_intelligence.services.prompt_manager import (
    PromptRenderer,
    PromptRepository,
)


class TestPromptRepository:
    def test_register_and_retrieve(self):
        repo = PromptRepository()
        pid = repo.register(
            PromptTemplate(name="test", template="Hello {name}!", variables=["name"])
        )
        assert pid is not None

        retrieved = repo.get(pid)
        assert retrieved is not None
        assert retrieved.name == "test"

    def test_get_by_name(self):
        repo = PromptRepository()
        repo.register(PromptTemplate(name="greeting", template="Hi {name}"))
        result = repo.get_by_name("greeting")
        assert result is not None
        assert result.name == "greeting"

    def test_list_all(self):
        repo = PromptRepository()
        repo.register(PromptTemplate(name="a", template="a"))
        repo.register(PromptTemplate(name="b", template="b"))
        assert len(repo.list_all()) == 2

    def test_auto_extract_variables(self):
        repo = PromptRepository()
        pid = repo.register(
            PromptTemplate(name="auto", template="Hello {name}, your {role} is ready!")
        )
        t = repo.get(pid)
        assert "name" in t.variables
        assert "role" in t.variables

    def test_versioning(self):
        repo = PromptRepository()
        pid = repo.register(PromptTemplate(name="v", template="v1", version="1.0"))
        versions = repo.get_versions(pid)
        assert len(versions) == 1
        assert versions[0].version == "1.0"

    def test_rollback(self):
        repo = PromptRepository()
        pid = repo.register(PromptTemplate(name="rb", template="v2", version="2.0"))
        repo.register(PromptTemplate(name="rb", template="v1", version="1.0", id=pid))

        rolled = repo.rollback(pid, "1.0")
        assert rolled is not None
        assert rolled.template == "v1"


class TestPromptRenderer:
    def test_renders_variables(self):
        repo = PromptRepository()
        pid = repo.register(
            PromptTemplate(
                name="greeting", template="Hello {name}!", variables=["name"]
            )
        )
        renderer = PromptRenderer()
        template = repo.get(pid)
        result = renderer.render(template, {"name": "World"})
        assert result.content == "Hello World!"
        assert result.missing_variables == []

    def test_detects_missing_variables(self):
        repo = PromptRepository()
        pid = repo.register(
            PromptTemplate(
                name="greeting",
                template="Hello {name}! You are {role}.",
                variables=["name", "role"],
            )
        )
        renderer = PromptRenderer()
        template = repo.get(pid)
        result = renderer.render(template, {"name": "Alice"})
        assert "role" in result.missing_variables
        assert result.missing_variables == ["role"]
