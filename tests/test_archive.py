from migration_intelligence.services.archive import (
    ArchiveInfo,
    archive,
    is_archived,
    restore,
)


class TestArchiveInfoDataclass:
    def test_defaults(self):
        info = ArchiveInfo()
        assert info.is_archived is False
        assert info.archived_at is None
        assert info.archived_by is None

    def test_custom_values(self):
        info = ArchiveInfo(is_archived=True, archived_by="user-1")
        assert info.is_archived is True
        assert info.archived_by == "user-1"


class TestArchive:
    def test_marks_as_archived(self):
        info = archive()
        assert info.is_archived is True

    def test_sets_archived_at(self):
        info = archive()
        assert info.archived_at is not None

    def test_sets_archived_by(self):
        info = archive(archived_by="user-1")
        assert info.archived_by == "user-1"

    def test_archived_by_optional(self):
        info = archive()
        assert info.archived_by is None


class TestRestore:
    def test_clears_archived_flag(self):
        info = archive()
        restored = restore()
        assert restored.is_archived is False

    def test_clears_archived_at(self):
        info = archive()
        restored = restore()
        assert restored.archived_at is None

    def test_clears_archived_by(self):
        info = archive(archived_by="user-1")
        restored = restore()
        assert restored.archived_by is None

    def test_restored_is_fresh(self):
        restored = restore()
        assert restored.is_archived is False
        assert restored.archived_at is None
        assert restored.archived_by is None


class TestIsArchived:
    def test_returns_true_when_archived(self):
        info = archive()
        assert is_archived(info) is True

    def test_returns_false_when_not_archived(self):
        info = ArchiveInfo()
        assert is_archived(info) is False

    def test_returns_false_after_restore(self):
        info = archive()
        restored = restore()
        assert is_archived(restored) is False
