class TestE2EProjectLifecycle:
    def test_full_project_lifecycle(self, client):
        admin_token = "mock_token_admin_admin"

        resp = client.post(
            "/api/v1/projects",
            json={
                "name": "E2E Test",
                "objective": "Test full lifecycle",
                "priority": 5,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 201
        project_id = resp.json()["data"]["id"]
        assert resp.json()["data"]["status"] == "created"

        resp = client.get(
            f"/api/v1/projects/{project_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["name"] == "E2E Test"

        resp = client.put(
            f"/api/v1/projects/{project_id}/config",
            json={"source_technology": "Java 8", "target_technology": "Java 17"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200

        resp = client.get(
            f"/api/v1/projects/{project_id}/config",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["source_technology"] == "Java 8"

        resp = client.post(
            f"/api/v1/projects/{project_id}/lifecycle/transition",
            params={"target_status": "active"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "active"

        resp = client.post(
            f"/api/v1/projects/{project_id}/lifecycle/archive",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "archived"


class TestE2EWorkflowExecution:
    def test_create_and_execute_workflow(self, client):
        resp = client.post(
            "/api/v1/workflows",
            params={"name": "e2e_workflow"},
            json={
                "steps": [
                    {"name": "analyze", "dependencies": []},
                    {"name": "generate", "dependencies": ["analyze"]},
                ]
            },
        )
        assert resp.status_code == 201
        workflow_id = resp.json()["data"]["id"]

        resp = client.get(f"/api/v1/workflows/{workflow_id}")
        assert resp.status_code == 200
        assert resp.json()["data"]["name"] == "e2e_workflow"

        resp = client.get("/api/v1/workflows")
        assert resp.status_code == 200
        assert len(resp.json()["data"]["items"]) >= 1


class TestE2EReporting:
    def test_report_lifecycle(self, client):
        resp = client.post(
            "/api/v1/projects",
            json={"name": "Report E2E", "objective": "Test reports"},
        )
        assert resp.status_code == 201
        project_id = resp.json()["data"]["id"]

        resp = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "E2E Report",
            },
        )
        assert resp.status_code == 201
        report_id = resp.json()["data"]["id"]

        resp = client.get(f"/api/v1/projects/{project_id}/reports")
        assert resp.status_code == 200
        assert len(resp.json()["data"]["items"]) >= 1

        resp = client.get(f"/api/v1/reports/{report_id}")
        assert resp.status_code == 200


class TestE2ESecurity:
    def test_auth_flow(self, client):
        resp = client.post(
            "/api/v1/auth/login",
            params={"username": "admin", "password": "admin"},
        )
        assert resp.status_code == 200
        token = resp.json()["data"]["token"]

        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["username"] == "admin"

        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    def test_health_endpoint(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"
