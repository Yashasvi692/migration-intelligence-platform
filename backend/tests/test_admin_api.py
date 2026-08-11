import pytest


@pytest.fixture
def admin_token(client):
    resp = client.post(
        "/api/v1/auth/login",
        params={"username": "admin", "password": "admin"},
    )
    return resp.json()["data"]["token"]


class TestAdminAPI:
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_admin_health(self, client):
        response = client.get("/api/v1/admin/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data["data"]

    def test_get_config_authenticated(self, client, admin_token):
        response = client.get(
            "/api/v1/admin/config",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert "runtime_config" in response.json()["data"]

    def test_get_config_unauthorized(self, client):
        response = client.get("/api/v1/admin/config")
        assert response.status_code == 401

    def test_update_config(self, client, admin_token):
        response = client.put(
            "/api/v1/admin/config",
            json={"max_upload_size_mb": 20},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["runtime_config"]["max_upload_size_mb"] == 20

    def test_update_config_invalid_key(self, client, admin_token):
        response = client.put(
            "/api/v1/admin/config",
            json={"invalid_key": True},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 400

    def test_get_metrics(self, client, admin_token):
        response = client.get(
            "/api/v1/admin/metrics",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["success"] is True
