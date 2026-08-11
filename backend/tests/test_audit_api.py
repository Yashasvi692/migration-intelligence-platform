import pytest
from migration_intelligence.services.audit_log import audit_log_service


@pytest.fixture
def admin_token(client):
    resp = client.post(
        "/api/v1/auth/login",
        params={"username": "admin", "password": "admin"},
    )
    return resp.json()["data"]["token"]


class TestAuditAPI:
    def test_get_logs_authenticated(self, client, admin_token):
        audit_log_service.log(
            actor="admin",
            action="test_action",
            resource_type="test",
        )
        response = client.get(
            "/api/v1/audit/logs",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_logs_unauthorized(self, client):
        response = client.get("/api/v1/audit/logs")
        assert response.status_code == 401

    def test_get_stats(self, client, admin_token):
        response = client.get(
            "/api/v1/audit/stats",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["success"] is True


class TestAuditServiceUnit:
    def test_log_and_search(self):
        entry = audit_log_service.log(
            actor="test_user",
            action="create",
            resource_type="project",
            resource_id="proj-123",
            details={"name": "Test"},
        )
        assert entry.actor == "test_user"
        assert entry.action == "create"

        results = audit_log_service.search(actor="test_user")
        assert len(results) >= 1
        assert results[0].action == "create"

    def test_search_filters(self):
        audit_log_service.log(
            actor="filter_user", action="login", resource_type="session"
        )
        results = audit_log_service.search(actor="filter_user", action="login")
        assert len(results) >= 1

        results = audit_log_service.search(actor="filter_user", action="nonexistent")
        assert len(results) == 0

    def test_stats(self):
        stats = audit_log_service.get_stats()
        assert "total_entries" in stats
        assert "unique_actors" in stats
        assert "actions" in stats
