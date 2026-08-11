from migration_intelligence.services.version import (
    VersionInfo,
    initial_version,
    next_version,
)


class TestVersionInfoDataclass:
    def test_defaults(self):
        info = VersionInfo(version="1.0")
        assert info.version == "1.0"
        assert info.published_at is None
        assert info.published_by is None
        assert info.change_summary is None
        assert info.previous_version is None

    def test_custom_values(self):
        info = VersionInfo(
            version="2.0",
            published_by="user-1",
            change_summary="Major update",
            previous_version="1.0",
        )
        assert info.version == "2.0"
        assert info.published_by == "user-1"
        assert info.change_summary == "Major update"
        assert info.previous_version == "1.0"


class TestInitialVersion:
    def test_creates_version_1_0(self):
        info = initial_version()
        assert info.version == "1.0"

    def test_sets_published_at(self):
        info = initial_version()
        assert info.published_at is not None

    def test_sets_published_by(self):
        info = initial_version(published_by="user-1")
        assert info.published_by == "user-1"

    def test_sets_change_summary(self):
        info = initial_version(change_summary="Initial release")
        assert info.change_summary == "Initial release"

    def test_no_previous_version(self):
        info = initial_version()
        assert info.previous_version is None

    def test_all_fields_optional(self):
        info = initial_version()
        assert info.version == "1.0"
        assert info.published_at is not None


class TestNextVersion:
    def test_increments_minor_version(self):
        v1 = initial_version()
        v2 = next_version(v1)
        assert v2.version == "1.1"

    def test_multiple_increments(self):
        v1 = initial_version()
        v2 = next_version(v1)
        v3 = next_version(v2)
        assert v2.version == "1.1"
        assert v3.version == "1.2"

    def test_sets_previous_version(self):
        v1 = initial_version()
        v2 = next_version(v1)
        assert v2.previous_version == v1.version

    def test_sets_published_at(self):
        v1 = initial_version()
        v2 = next_version(v1)
        assert v2.published_at is not None

    def test_sets_published_by(self):
        v1 = initial_version(published_by="user-1")
        v2 = next_version(v1, published_by="user-2")
        assert v2.published_by == "user-2"

    def test_sets_change_summary(self):
        v1 = initial_version()
        v2 = next_version(v1, change_summary="Fixed compatibility")
        assert v2.change_summary == "Fixed compatibility"

    def test_preserves_current_immutable(self):
        v1 = initial_version()
        v2 = next_version(v1)
        assert v1.version == "1.0"
        assert v2.version == "1.1"
