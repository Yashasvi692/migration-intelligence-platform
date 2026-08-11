import pytest
from migration_intelligence.services.auth import (
    ROLE_PERMISSIONS,
    Permission,
    Role,
    auth_service,
)


class TestPermissionCoverage:
    def test_all_permissions_defined(self):
        expected = {
            "project:create",
            "project:read",
            "project:update",
            "project:delete",
            "workflow:execute",
            "workflow:read",
            "admin:access",
            "file:upload",
            "file:read",
            "file:delete",
            "config:read",
            "config:write",
            "metrics:read",
            "report:read",
            "report:create",
        }
        actual = {p.value for p in Permission}
        assert actual == expected, f"Missing permissions: {expected - actual}"

    def test_admin_has_all_permissions(self):
        admin = auth_service.authenticate("admin", "admin")
        assert admin is not None
        expected = ROLE_PERMISSIONS[Role.ADMIN]
        for perm in expected:
            assert admin.has_permission(perm), f"Admin missing {perm.value}"

    def test_analyst_permissions(self):
        analyst = auth_service.authenticate("analyst", "analyst")
        assert analyst is not None
        expected = ROLE_PERMISSIONS[Role.ANALYST]
        for perm in expected:
            assert analyst.has_permission(perm), f"Analyst missing {perm.value}"
        denied = set(Permission) - expected
        for perm in denied:
            assert not analyst.has_permission(perm), (
                f"Analyst should not have {perm.value}"
            )

    def test_engineer_permissions(self):
        engineer = auth_service.authenticate("engineer", "engineer")
        assert engineer is not None
        expected = ROLE_PERMISSIONS[Role.ENGINEER]
        for perm in expected:
            assert engineer.has_permission(perm), f"Engineer missing {perm.value}"
        denied = set(Permission) - expected
        for perm in denied:
            assert not engineer.has_permission(perm), (
                f"Engineer should not have {perm.value}"
            )

    def test_viewer_read_only(self):
        viewer = auth_service.authenticate("viewer", "viewer")
        assert viewer is not None
        expected = ROLE_PERMISSIONS[Role.VIEWER]
        for perm in expected:
            assert viewer.has_permission(perm), f"Viewer missing {perm.value}"
        denied = set(Permission) - expected
        for perm in denied:
            assert not viewer.has_permission(perm), (
                f"Viewer should not have {perm.value}"
            )

    def test_role_hierarchy_admin(self):
        admin = auth_service.authenticate("admin", "admin")
        assert admin is not None
        assert admin.has_role(Role.VIEWER)
        assert admin.has_role(Role.ENGINEER)
        assert admin.has_role(Role.ANALYST)
        assert admin.has_role(Role.ADMIN)

    def test_role_hierarchy_engineer(self):
        engineer = auth_service.authenticate("engineer", "engineer")
        assert engineer is not None
        assert engineer.has_role(Role.VIEWER)
        assert engineer.has_role(Role.ENGINEER)
        assert engineer.has_role(Role.ANALYST)
        assert not engineer.has_role(Role.ADMIN)

    def test_role_hierarchy_viewer(self):
        viewer = auth_service.authenticate("viewer", "viewer")
        assert viewer is not None
        assert viewer.has_role(Role.VIEWER)
        assert not viewer.has_role(Role.ENGINEER)
        assert not viewer.has_role(Role.ANALYST)
        assert not viewer.has_role(Role.ADMIN)

    def test_permission_denied_raises(self):
        from fastapi import HTTPException
        from migration_intelligence.services.auth import RequirePermission

        viewer = auth_service.authenticate("viewer", "viewer")
        assert viewer is not None

        checker = RequirePermission(Permission.ADMIN_ACCESS)
        with pytest.raises(HTTPException) as exc:
            import asyncio

            asyncio.run(checker(user=viewer))
        assert exc.value.status_code == 403

    def test_permission_granted_passes(self):
        from migration_intelligence.services.auth import RequirePermission

        admin = auth_service.authenticate("admin", "admin")
        assert admin is not None

        checker = RequirePermission(Permission.ADMIN_ACCESS)
        import asyncio

        result = asyncio.run(checker(user=admin))
        assert result == admin

    def test_unauthenticated_raises(self):
        from fastapi import HTTPException
        from migration_intelligence.services.auth import RequirePermission

        checker = RequirePermission(Permission.PROJECT_READ)
        import asyncio

        with pytest.raises(HTTPException) as exc:
            asyncio.run(checker(user=None))
        assert exc.value.status_code == 401

    def test_token_auth_round_trip(self):
        for username in ("admin", "analyst", "engineer", "viewer"):
            user = auth_service.authenticate(username, username)
            assert user is not None
            token = auth_service.create_token(user)
            assert token.startswith("mock_token_")
            verified = auth_service.verify_token(token)
            assert verified is not None
            assert verified.username == username
            assert verified.role == user.role

    def test_invalid_token_returns_none(self):
        assert auth_service.verify_token("bad_token") is None
        assert auth_service.verify_token("") is None
        assert auth_service.verify_token("mock_token_unknown_user") is None


class TestEndpointAuthorization:
    admin_token: str = "mock_token_admin_admin"
    viewer_token: str = "mock_token_viewer_viewer"

    def test_health_public(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_admin_metrics_admin_access(self, client):
        response = client.get(
            "/api/v1/admin/metrics",
            headers={"Authorization": f"Bearer {self.admin_token}"},
        )
        assert response.status_code == 200

    def test_audit_logs_requires_auth(self, client):
        response = client.get("/api/v1/audit/logs")
        assert response.status_code == 401

    def test_audit_logs_admin_access(self, client):
        response = client.get(
            "/api/v1/audit/logs",
            headers={"Authorization": f"Bearer {self.admin_token}"},
        )
        assert response.status_code == 200

    def test_audit_logs_viewer_denied(self, client):
        response = client.get(
            "/api/v1/audit/logs",
            headers={"Authorization": f"Bearer {self.viewer_token}"},
        )
        assert response.status_code == 403

    def test_admin_config_write_viewer_denied(self, client):
        response = client.get(
            "/api/v1/admin/config",
            headers={"Authorization": f"Bearer {self.viewer_token}"},
        )
        assert response.status_code == 403

    def test_auth_me_requires_auth(self, client):
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401

    def test_auth_me_with_token(self, client):
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {self.admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["username"] == "admin"

    def test_public_endpoints_accessible(self, client):
        public_endpoints = [
            ("POST", "/api/v1/auth/login?username=admin&password=admin"),
            ("GET", "/health"),
        ]
        for method, path in public_endpoints:
            if method == "GET":
                response = client.get(path)
            else:
                response = client.post(path)
            assert response.status_code in (200, 201), f"{method} {path} failed"
