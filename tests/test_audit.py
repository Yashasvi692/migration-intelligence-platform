from migration_intelligence.services.audit import (
    AuditMetadata,
    create_audit_metadata,
    update_audit_metadata,
)


class TestAuditMetadataDataclass:
    def test_defaults(self):
        meta = AuditMetadata()
        assert meta.created_by is None
        assert meta.modified_by is None
        assert meta.created_at is None
        assert meta.modified_at is None

    def test_custom_values(self):
        meta = AuditMetadata(
            created_by="user-1",
            modified_by="user-1",
        )
        assert meta.created_by == "user-1"
        assert meta.modified_by == "user-1"


class TestCreateAuditMetadata:
    def test_sets_created_and_modified(self):
        meta = create_audit_metadata("user-1")
        assert meta.created_by == "user-1"
        assert meta.modified_by == "user-1"

    def test_sets_timestamps(self):
        meta = create_audit_metadata()
        assert meta.created_at is not None
        assert meta.modified_at is not None

    def test_timestamps_are_identical_on_create(self):
        meta = create_audit_metadata("user-1")
        assert meta.created_at == meta.modified_at

    def test_none_user(self):
        meta = create_audit_metadata()
        assert meta.created_by is None
        assert meta.modified_by is None


class TestUpdateAuditMetadata:
    def test_updates_modified_by(self):
        meta = create_audit_metadata("user-1")
        result = update_audit_metadata(meta, "user-2")
        assert result.modified_by == "user-2"
        assert result.created_by == "user-1"

    def test_preserves_created_at(self):
        meta = create_audit_metadata("user-1")
        created_at = meta.created_at
        result = update_audit_metadata(meta, "user-2")
        assert result.created_at == created_at

    def test_updates_modified_at(self):
        meta = create_audit_metadata("user-1")
        result = update_audit_metadata(meta, "user-2")
        assert result.modified_at is not None
        assert result.modified_at >= result.created_at

    def test_none_modified_by(self):
        meta = create_audit_metadata("user-1")
        result = update_audit_metadata(meta)
        assert result.modified_by is None
