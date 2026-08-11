import uuid

from migration_intelligence.services.identifier import (
    generate_id,
    is_valid_id,
    parse_id,
)


class TestGenerateId:
    def test_returns_uuid(self):
        result = generate_id()
        assert isinstance(result, uuid.UUID)

    def test_unique_across_calls(self):
        ids = {generate_id() for _ in range(100)}
        assert len(ids) == 100

    def test_version_4(self):
        result = generate_id()
        assert result.version == 4


class TestParseId:
    def test_valid_uuid_string(self):
        raw = "550e8400-e29b-41d4-a716-446655440000"
        result = parse_id(raw)
        assert result == uuid.UUID(raw)

    def test_valid_uuid_object(self):
        obj = uuid.uuid4()
        result = parse_id(obj)
        assert result == obj

    def test_none_input(self):
        assert parse_id(None) is None

    def test_invalid_string(self):
        assert parse_id("not-a-uuid") is None

    def test_empty_string(self):
        assert parse_id("") is None


class TestIsValidId:
    def test_valid_uuid_string(self):
        assert is_valid_id("550e8400-e29b-41d4-a716-446655440000") is True

    def test_valid_uuid_object(self):
        assert is_valid_id(uuid.uuid4()) is True

    def test_none_input(self):
        assert is_valid_id(None) is False

    def test_invalid_string(self):
        assert is_valid_id("not-a-uuid") is False
