import uuid


class TestProjectAPI:
    def test_create_project(self, client):
        response = client.post(
            "/api/v1/projects",
            json={"name": "Test Project", "objective": "Migrate legacy", "priority": 5},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["name"] == "Test Project"
        assert data["data"]["status"] == "created"
        assert "id" in data["data"]

    def test_create_project_validation(self, client):
        response = client.post(
            "/api/v1/projects",
            json={"name": ""},
        )
        assert response.status_code == 422

    def test_get_project(self, client):
        create_resp = client.post(
            "/api/v1/projects",
            json={"name": "Get Test"},
        )
        project_id = create_resp.json()["data"]["id"]

        response = client.get(f"/api/v1/projects/{project_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["name"] == "Get Test"

    def test_get_project_not_found(self, client):
        response = client.get(f"/api/v1/projects/{uuid.uuid4()}")
        assert response.status_code == 404

    def test_update_project(self, client):
        create_resp = client.post(
            "/api/v1/projects",
            json={"name": "Original"},
        )
        project_id = create_resp.json()["data"]["id"]

        response = client.patch(
            f"/api/v1/projects/{project_id}",
            json={"name": "Updated", "priority": 10},
        )
        assert response.status_code == 200
        assert response.json()["data"]["name"] == "Updated"
        assert response.json()["data"]["priority"] == 10

    def test_delete_project(self, client):
        create_resp = client.post(
            "/api/v1/projects",
            json={"name": "Delete Me"},
        )
        project_id = create_resp.json()["data"]["id"]

        response = client.delete(f"/api/v1/projects/{project_id}")
        assert response.status_code == 200

        response = client.get(f"/api/v1/projects/{project_id}")
        assert response.status_code == 404

    def test_list_projects(self, client):
        for i in range(3):
            client.post("/api/v1/projects", json={"name": f"List Test {i}"})

        response = client.get("/api/v1/projects")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]["items"]) >= 3
