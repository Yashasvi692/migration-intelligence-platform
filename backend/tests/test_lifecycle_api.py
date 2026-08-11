import pytest


@pytest.fixture
def project_id(client):
    resp = client.post("/api/v1/projects", json={"name": "Lifecycle Test"})
    return resp.json()["data"]["id"]


class TestLifecycleAPI:
    def test_transition_to_active(self, client, project_id):
        response = client.post(
            f"/api/v1/projects/{project_id}/lifecycle/transition",
            params={"target_status": "active"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "active"

    def test_transition_invalid(self, client, project_id):
        response = client.post(
            f"/api/v1/projects/{project_id}/lifecycle/transition",
            params={"target_status": "completed"},
        )
        assert response.status_code == 400
        assert "INVALID_TRANSITION" in response.text

    def test_archive(self, client, project_id):
        client.post(
            f"/api/v1/projects/{project_id}/lifecycle/transition",
            params={"target_status": "active"},
        )
        response = client.post(
            f"/api/v1/projects/{project_id}/lifecycle/archive",
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "archived"

    def test_history(self, client, project_id):
        response = client.get(
            f"/api/v1/projects/{project_id}/lifecycle/history",
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) >= 1

    def test_full_lifecycle(self, client, project_id):
        client.post(
            f"/api/v1/projects/{project_id}/lifecycle/transition",
            params={"target_status": "active"},
        )
        client.post(
            f"/api/v1/projects/{project_id}/lifecycle/transition",
            params={"target_status": "analyzed"},
        )
        resp = client.post(
            f"/api/v1/projects/{project_id}/lifecycle/transition",
            params={"target_status": "completed"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "completed"
        assert resp.json()["data"]["completed_at"] is not None
