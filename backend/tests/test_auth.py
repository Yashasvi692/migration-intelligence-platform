from migration_intelligence.services.auth import (
    Permission,
    Role,
    User,
    auth_service,
)


class TestAuthAPI:
    def test_login_admin(self, client):
        response = client.post(
            "/api/v1/auth/login",
            params={"username": "admin", "password": "admin"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["role"] == "admin"
        assert "token" in data["data"]

    def test_login_invalid(self, client):
        response = client.post(
            "/api/v1/auth/login",
            params={"username": "admin", "password": "wrong"},
        )
        assert response.status_code == 401

    def test_login_analyst(self, client):
        response = client.post(
            "/api/v1/auth/login",
            params={"username": "analyst", "password": "analyst"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["role"] == "analyst"

    def test_get_me_authenticated(self, client):
        login_resp = client.post(
            "/api/v1/auth/login",
            params={"username": "admin", "password": "admin"},
        )
        token = login_resp.json()["data"]["token"]

        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["username"] == "admin"

    def test_get_me_unauthenticated(self, client):
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401


class TestAuthServiceUnit:
    def test_authenticate_valid(self):
        user = auth_service.authenticate("admin", "admin")
        assert user is not None
        assert user.role == Role.ADMIN

    def test_authenticate_invalid(self):
        user = auth_service.authenticate("admin", "wrong")
        assert user is None

    def test_role_permissions(self):
        admin = User(id="1", username="admin", role=Role.ADMIN)
        viewer = User(id="2", username="viewer", role=Role.VIEWER)
        assert admin.has_permission(Permission.ADMIN_ACCESS) is True
        assert viewer.has_permission(Permission.ADMIN_ACCESS) is False
        assert viewer.has_permission(Permission.PROJECT_READ) is True
        assert viewer.has_permission(Permission.PROJECT_CREATE) is False

    def test_role_hierarchy(self):
        admin = User(id="1", username="admin", role=Role.ADMIN)
        viewer = User(id="2", username="viewer", role=Role.VIEWER)
        engineer = User(id="3", username="engineer", role=Role.ENGINEER)
        assert admin.has_role(Role.VIEWER) is True
        assert admin.has_role(Role.ADMIN) is True
        assert engineer.has_role(Role.VIEWER) is True
        assert engineer.has_role(Role.ADMIN) is False
        assert viewer.has_role(Role.VIEWER) is True
        assert viewer.has_role(Role.ENGINEER) is False

    def test_token_creation_and_verification(self):
        user = auth_service.authenticate("admin", "admin")
        assert user is not None
        token = auth_service.create_token(user)
        assert token.startswith("mock_token_")
        verified = auth_service.verify_token(token)
        assert verified is not None
        assert verified.username == "admin"
