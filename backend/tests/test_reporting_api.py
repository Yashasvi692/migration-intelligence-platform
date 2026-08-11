import uuid

import pytest


@pytest.fixture
def project_id(client):
    resp = client.post("/api/v1/projects", json={"name": "Report Test Project"})
    return resp.json()["data"]["id"]


class TestReportCRUD:
    def test_create_report(self, client, project_id):
        response = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Executive Summary Q3",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == "Executive Summary Q3"
        assert data["data"]["status"] == "requested"
        assert data["data"]["report_type"] == "executive"

    def test_create_report_with_sections(self, client, project_id):
        response = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "technical_assessment",
                "title": "Technical Assessment",
                "sections": [
                    {
                        "section_type": "executive_summary",
                        "title": "Summary",
                        "content": {"text": "Overview"},
                        "sort_order": 1,
                    },
                    {
                        "section_type": "findings",
                        "title": "Findings",
                        "sort_order": 2,
                    },
                ],
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert len(data["data"]["sections"]) == 2

    def test_list_reports(self, client, project_id):
        client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Report A",
            },
        )
        client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "risk_assessment",
                "title": "Report B",
            },
        )
        response = client.get(f"/api/v1/projects/{project_id}/reports")
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["total"] >= 2

    def test_get_report(self, client, project_id):
        create_resp = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Get Test",
            },
        )
        report_id = create_resp.json()["data"]["id"]
        response = client.get(f"/api/v1/reports/{report_id}")
        assert response.status_code == 200
        assert response.json()["data"]["title"] == "Get Test"

    def test_update_report(self, client, project_id):
        create_resp = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Original",
            },
        )
        report_id = create_resp.json()["data"]["id"]
        response = client.patch(
            f"/api/v1/reports/{report_id}",
            json={"title": "Updated Title", "scope": "Full assessment"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["title"] == "Updated Title"
        assert data["data"]["scope"] == "Full assessment"

    def test_delete_report(self, client, project_id):
        create_resp = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "To Delete",
            },
        )
        report_id = create_resp.json()["data"]["id"]
        del_resp = client.delete(f"/api/v1/reports/{report_id}")
        assert del_resp.status_code == 200
        get_resp = client.get(f"/api/v1/reports/{report_id}")
        assert get_resp.status_code == 404

    def test_report_not_found(self, client):
        import uuid

        response = client.get(f"/api/v1/reports/{uuid.uuid4()}")
        assert response.status_code == 404


class TestReportLifecycle:
    def test_publish_report(self, client, project_id):
        create_resp = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Publish Test",
            },
        )
        report_id = create_resp.json()["data"]["id"]
        response = client.post(f"/api/v1/reports/{report_id}/publish")
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "published"

    def test_validate_report(self, client, project_id):
        create_resp = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Validate Test",
            },
        )
        report_id = create_resp.json()["data"]["id"]
        response = client.post(f"/api/v1/reports/{report_id}/validate")
        assert response.status_code == 200

    def test_generate_summary(self, client, project_id):
        create_resp = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Summary Test",
            },
        )
        report_id = create_resp.json()["data"]["id"]
        response = client.post(f"/api/v1/reports/{report_id}/generate-summary")
        assert response.status_code == 200
        assert response.json()["data"]["executive_summary"] is not None

    def test_search_reports(self, client, project_id):
        client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Search Me Please",
            },
        )
        response = client.get(
            f"/api/v1/reports/search?q=Search&project_id={project_id}"
        )
        assert response.status_code == 200
        assert response.json()["data"]["total"] >= 1


class TestReportTemplates:
    def test_create_template(self, client):
        uid = uuid.uuid4().hex[:8]
        response = client.post(
            "/api/v1/report-templates",
            json={
                "name": f"Executive Summary Template {uid}",
                "report_type": "executive",
                "intended_audience": "executive",
                "description": "Standard executive report",
                "section_definitions": {
                    "executive_summary": {
                        "title": "Executive Summary",
                        "sort_order": 1,
                    },
                    "findings": {"title": "Key Findings", "sort_order": 2},
                },
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["data"]["name"] == f"Executive Summary Template {uid}"

    def test_list_templates(self, client):
        uid = uuid.uuid4().hex[:8]
        client.post(
            "/api/v1/report-templates",
            json={"name": f"Template A {uid}", "report_type": "executive"},
        )
        client.post(
            "/api/v1/report-templates",
            json={"name": f"Template B {uid}", "report_type": "technical_assessment"},
        )
        response = client.get("/api/v1/report-templates")
        assert response.status_code == 200
        assert response.json()["data"]["total"] >= 2

    def test_get_template(self, client):
        uid = uuid.uuid4().hex[:8]
        create_resp = client.post(
            "/api/v1/report-templates",
            json={"name": f"Get Template {uid}", "report_type": "executive"},
        )
        template_id = create_resp.json()["data"]["id"]
        response = client.get(f"/api/v1/report-templates/{template_id}")
        assert response.status_code == 200

    def test_create_report_from_template(self, client, project_id):
        uid = uuid.uuid4().hex[:8]
        template_resp = client.post(
            "/api/v1/report-templates",
            json={
                "name": f"From Template {uid}",
                "report_type": "executive",
                "section_definitions": {
                    "executive_summary": {"title": "Summary", "sort_order": 1},
                },
            },
        )
        template_id = template_resp.json()["data"]["id"]
        response = client.post(
            f"/api/v1/projects/{project_id}/reports/from-template/{template_id}",
            params={"title": "Template-Based Report"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["data"]["title"] == "Template-Based Report"
        assert len(data["data"]["sections"]) == 1


class TestReportExport:
    def test_export_json(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Export JSON",
            },
        )
        report_id = create.json()["data"]["id"]
        resp = client.post(
            f"/api/v1/reports/{report_id}/export",
            json={"format": "json"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["format"] == "json"
        assert data["filename"].endswith(".json")

    def test_export_html(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Export HTML",
            },
        )
        report_id = create.json()["data"]["id"]
        resp = client.post(
            f"/api/v1/reports/{report_id}/export",
            json={"format": "html"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["format"] == "html"
        assert "<!DOCTYPE html>" in data["content"]

    def test_export_txt(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Export TXT",
            },
        )
        report_id = create.json()["data"]["id"]
        resp = client.post(
            f"/api/v1/reports/{report_id}/export",
            json={"format": "txt"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["format"] == "txt"

    def test_export_not_found(self, client):
        resp = client.post(
            f"/api/v1/reports/{uuid.uuid4()}/export",
            json={"format": "json"},
        )
        assert resp.status_code == 404


class TestShareLinks:
    def test_create_share_link(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Share Test",
            },
        )
        report_id = create.json()["data"]["id"]
        resp = client.post(
            "/api/v1/share-links",
            json={"report_id": report_id, "expires_in_days": 7, "permission": "view"},
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["permission"] == "view"
        assert "token" in data

    def test_get_share_link(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Share Get",
            },
        )
        report_id = create.json()["data"]["id"]
        link_resp = client.post(
            "/api/v1/share-links",
            json={"report_id": report_id},
        )
        token = link_resp.json()["data"]["token"]
        resp = client.get(f"/api/v1/share-links/{token}")
        assert resp.status_code == 200
        assert resp.json()["data"]["token"] == token

    def test_revoke_share_link(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Share Revoke",
            },
        )
        report_id = create.json()["data"]["id"]
        link_resp = client.post(
            "/api/v1/share-links",
            json={"report_id": report_id},
        )
        link_id = link_resp.json()["data"]["id"]
        resp = client.delete(f"/api/v1/share-links/{link_id}")
        assert resp.status_code == 200


class TestReportSchedules:
    def test_create_schedule(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Schedule Test",
            },
        )
        report_id = create.json()["data"]["id"]
        resp = client.post(
            "/api/v1/report-schedules",
            json={
                "report_id": report_id,
                "cron_expression": "0 6 * * 1",
                "recipients": ["admin@example.com"],
            },
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["active"] is True

    def test_list_schedules(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Schedule List",
            },
        )
        report_id = create.json()["data"]["id"]
        client.post(
            "/api/v1/report-schedules",
            json={"report_id": report_id, "cron_expression": "0 6 * * 1"},
        )
        client.post(
            "/api/v1/report-schedules",
            json={"report_id": report_id, "cron_expression": "0 12 * * 3"},
        )
        resp = client.get("/api/v1/report-schedules")
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] >= 2

    def test_delete_schedule(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Schedule Del",
            },
        )
        report_id = create.json()["data"]["id"]
        sched = client.post(
            "/api/v1/report-schedules",
            json={"report_id": report_id, "cron_expression": "0 6 * * 1"},
        )
        sched_id = sched.json()["data"]["id"]
        resp = client.delete(f"/api/v1/report-schedules/{sched_id}")
        assert resp.status_code == 200


class TestReportQuality:
    def test_quality_validation(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Quality Test",
            },
        )
        report_id = create.json()["data"]["id"]
        resp = client.post(f"/api/v1/reports/{report_id}/quality")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert "formatting" in data
        assert "citations" in data
        assert "export" in data
        assert "accessibility" in data

    def test_quality_not_found(self, client):
        resp = client.post(f"/api/v1/reports/{uuid.uuid4()}/quality")
        assert resp.status_code == 404

    def test_quality_with_findings(self, client, project_id):
        create = client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={
                "project_id": project_id,
                "report_type": "executive",
                "title": "Quality Full",
            },
        )
        report_id = create.json()["data"]["id"]
        client.patch(
            f"/api/v1/reports/{report_id}",
            json={
                "executive_summary": "A complete summary.",
                "findings": {"risks": [{"severity": "high", "desc": "Critical issue"}]},
                "recommendations": {"items": [{"action": "Upgrade"}]},
                "report_metadata": {"generated_by": "system"},
            },
        )
        resp = client.post(f"/api/v1/reports/{report_id}/quality")
        assert resp.status_code == 200
