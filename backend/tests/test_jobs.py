from migration_intelligence.services.job_queue import JobPriority, JobQueue


class TestJobAPI:
    def test_create_job(self, client):
        response = client.post(
            "/api/v1/workflows/jobs",
            params={"name": "test_job", "priority": "medium"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["name"] == "test_job"
        assert data["data"]["status"] == "pending"

    def test_get_job(self, client):
        create_resp = client.post(
            "/api/v1/workflows/jobs",
            params={"name": "get_job", "priority": "low"},
        )
        job_id = create_resp.json()["data"]["id"]

        response = client.get(f"/api/v1/workflows/jobs/{job_id}")
        assert response.status_code == 200
        assert response.json()["data"]["name"] == "get_job"

    def test_cancel_job(self, client):
        create_resp = client.post(
            "/api/v1/workflows/jobs",
            params={"name": "cancel_job", "priority": "low"},
        )
        job_id = create_resp.json()["data"]["id"]

        response = client.post(f"/api/v1/workflows/jobs/{job_id}/cancel")
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "cancelled"

    def test_list_jobs(self, client):
        for i in range(3):
            client.post(
                "/api/v1/workflows/jobs",
                params={"name": f"list_job_{i}", "priority": "low"},
            )
        response = client.get("/api/v1/workflows/jobs")
        assert response.status_code == 200
        assert len(response.json()["data"]["items"]) >= 3


class TestJobQueueUnit:
    def test_enqueue_and_process(self):
        queue = JobQueue()
        calls = []

        async def dummy_handler(**kwargs):
            calls.append("called")
            return {"ok": True}

        job = queue.enqueue("test", dummy_handler, JobPriority.HIGH)
        assert job.status.value == "pending"
        assert job.priority == JobPriority.HIGH
