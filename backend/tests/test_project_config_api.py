import pytest


@pytest.fixture
def project_id(client):
    resp = client.post("/api/v1/projects", json={"name": "Config Test"})
    return resp.json()["data"]["id"]


class TestProjectConfigAPI:
    def test_create_config(self, client, project_id):
        response = client.put(
            f"/api/v1/projects/{project_id}/config",
            json={
                "source_technology": "Java 8",
                "target_technology": "Java 17",
                "preferences": {"parallel": True},
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["source_technology"] == "Java 8"

    def test_get_config(self, client, project_id):
        client.put(
            f"/api/v1/projects/{project_id}/config",
            json={"source_technology": "Python 3.9"},
        )
        response = client.get(f"/api/v1/projects/{project_id}/config")
        assert response.status_code == 200
        assert response.json()["data"]["source_technology"] == "Python 3.9"

    def test_update_config(self, client, project_id):
        client.put(
            f"/api/v1/projects/{project_id}/config",
            json={"source_technology": "Original"},
        )
        response = client.patch(
            f"/api/v1/projects/{project_id}/config",
            json={"source_technology": "Updated", "target_technology": "Go"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["source_technology"] == "Updated"
        assert data["data"]["target_technology"] == "Go"

    def test_delete_config(self, client, project_id):
        client.put(
            f"/api/v1/projects/{project_id}/config",
            json={"source_technology": "Temporary"},
        )
        response = client.delete(f"/api/v1/projects/{project_id}/config")
        assert response.status_code == 200

        response = client.get(f"/api/v1/projects/{project_id}/config")
        assert response.status_code == 404

    def test_config_not_found(self, client):
        import uuid

        response = client.get(f"/api/v1/projects/{uuid.uuid4()}/config")
        assert response.status_code == 404
