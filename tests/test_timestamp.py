from datetime import datetime, timezone

from migration_intelligence.services.timestamp import (
    format_timestamp,
    now,
    parse_timestamp,
)


class TestNow:
    def test_returns_datetime(self):
        result = now()
        assert isinstance(result, datetime)

    def test_utc_timezone(self):
        result = now()
        assert result.tzinfo is not None
        assert result.tzinfo.utcoffset(result) == timezone.utc.utcoffset(result)

    def test_recent(self):
        before = datetime.now(timezone.utc)
        result = now()
        after = datetime.now(timezone.utc)
        assert before <= result <= after


class TestFormatTimestamp:
    def test_formats_datetime(self):
        dt = datetime(2024, 1, 15, 10, 30, 0, tzinfo=timezone.utc)
        result = format_timestamp(dt)
        assert isinstance(result, str)
        assert "2024" in result

    def test_returns_none_for_none(self):
        assert format_timestamp(None) is None


class TestParseTimestamp:
    def test_valid_iso_string(self):
        result = parse_timestamp("2024-01-15T10:30:00+00:00")
        assert result is not None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_valid_datetime_object(self):
        dt = datetime(2024, 1, 15, tzinfo=timezone.utc)
        result = parse_timestamp(dt)
        assert result == dt

    def test_none_input(self):
        assert parse_timestamp(None) is None

    def test_invalid_string(self):
        assert parse_timestamp("not-a-timestamp") is None

    def test_empty_string(self):
        assert parse_timestamp("") is None
