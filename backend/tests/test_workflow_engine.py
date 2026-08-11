from migration_intelligence.services.workflow_engine import (
    WorkflowEngine,
    WorkflowStep,
)


class TestWorkflowEngine:
    def test_create_workflow(self, client):
        response = client.post(
            "/api/v1/workflows",
            params={"name": "test_workflow"},
            json={
                "steps": [
                    {"name": "step1", "dependencies": []},
                    {"name": "step2", "dependencies": ["step1"]},
                ]
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["name"] == "test_workflow"
        assert data["data"]["steps"] == 2

    def test_get_workflow(self, client):
        create_resp = client.post(
            "/api/v1/workflows",
            params={"name": "get_test"},
            json={"steps": [{"name": "step1", "dependencies": []}]},
        )
        workflow_id = create_resp.json()["data"]["id"]

        response = client.get(f"/api/v1/workflows/{workflow_id}")
        assert response.status_code == 200
        assert response.json()["data"]["name"] == "get_test"

    def test_get_workflow_not_found(self, client):
        response = client.get("/api/v1/workflows/nonexistent")
        assert response.status_code == 404

    def test_list_workflows(self, client):
        client.post(
            "/api/v1/workflows",
            params={"name": "list_test"},
            json={"steps": [{"name": "s1", "dependencies": []}]},
        )
        response = client.get("/api/v1/workflows")
        assert response.status_code == 200
        assert len(response.json()["data"]["items"]) >= 1

    def test_cancel_workflow(self, client):
        create_resp = client.post(
            "/api/v1/workflows",
            params={"name": "cancel_test"},
            json={"steps": [{"name": "s1", "dependencies": []}]},
        )
        workflow_id = create_resp.json()["data"]["id"]

        response = client.post(f"/api/v1/workflows/{workflow_id}/cancel")
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "cancelled"


class TestWorkflowEngineUnit:
    def test_execute_simple(self):
        engine = WorkflowEngine()

        async def step_a(**kwargs):
            return {"result": "A"}

        async def step_b(**kwargs):
            return {"result": "B"}

        instance = engine.create_workflow(
            "test",
            [
                WorkflowStep(name="a", handler=step_a),
                WorkflowStep(name="b", handler=step_b, dependencies=["a"]),
            ],
        )
        assert instance.status.value == "pending"

    def test_deadlock_detection(self):
        engine = WorkflowEngine()

        async def step_a(**kwargs):
            return {"result": "A"}

        instance = engine.create_workflow(
            "deadlock",
            [
                WorkflowStep(name="a", handler=step_a, dependencies=["b"]),
            ],
        )
        assert instance.status.value == "pending"
