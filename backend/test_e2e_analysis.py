"""End-to-end test for the Migration Intelligence analysis pipeline.

Replicates the pattern from tests/conftest.py (PostgreSQL test database, TestClient).
Exercises: create -> analyze -> get context -> get knowledge -> get intelligence.
"""

import asyncio
import os
import sys
import traceback

os.environ.setdefault("APP_ENV", "test")
_test_url = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/migration_intelligence_test",
)
os.environ["DATABASE_URL"] = _test_url

_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if _src not in sys.path:
    sys.path.insert(0, _src)

from fastapi.testclient import TestClient
from migration_intelligence.main import app

PASS = 0
FAIL = 0
ERRORS: list[str] = []


def _prepare_test_db() -> None:
    from urllib.parse import urlparse

    import asyncpg

    parsed = urlparse(_test_url)
    dbname = parsed.path.lstrip("/")
    maintenance = parsed._replace(scheme="postgresql", path="/postgres").geturl()
    test_dsn = parsed._replace(scheme="postgresql").geturl()

    async def _prepare() -> None:
        conn = await asyncpg.connect(maintenance)
        try:
            exists = await conn.fetchval(
                "SELECT 1 FROM pg_database WHERE datname = $1", dbname
            )
            if not exists:
                await conn.execute(f'CREATE DATABASE "{dbname}"')
        finally:
            await conn.close()
        conn = await asyncpg.connect(test_dsn)
        try:
            rows = await conn.fetch(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )
            for row in rows:
                await conn.execute(f'DROP TABLE IF EXISTS "{row["tablename"]}" CASCADE')
        finally:
            await conn.close()

    asyncio.run(_prepare())


def check(label: str, condition: bool, detail: str = "") -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  [PASS] {label}")
    else:
        FAIL += 1
        msg = f"  [FAIL] {label}{' — ' + detail if detail else ''}"
        print(msg)
        ERRORS.append(msg)


def main() -> int:
    global PASS, FAIL, ERRORS
    PASS = 0
    FAIL = 0
    ERRORS.clear()

    print("=" * 70)
    print("E2E Analysis Pipeline Test")
    print("=" * 70)

    _prepare_test_db()

    try:
        with TestClient(app) as client:
            # ------------------------------------------------------------------
            # 1. Health check
            # ------------------------------------------------------------------
            print("\n--- 1. Health check ---")
            resp = client.get("/health")
            check("GET /health returns 200", resp.status_code == 200)
            if resp.status_code == 200:
                check("Body shows healthy", resp.json().get("status") == "healthy")

            # ------------------------------------------------------------------
            # 2. Create a project with technology fields
            # ------------------------------------------------------------------
            print("\n--- 2. Create project ---")
            project_payload = {
                "name": "E2E Analysis Test",
                "objective": "Migrate from Java 8 to Java 17",
                "current_technology": "Java 8",
                "target_technology": "Java 17",
                "current_version": "8",
                "target_version": "17",
                "priority": 5,
            }
            resp = client.post("/api/v1/projects", json=project_payload)
            check(
                "POST /api/v1/projects returns 201",
                resp.status_code == 201,
                str(resp.text),
            )
            if resp.status_code != 201:
                print(f"  Response body: {resp.text}")
                return 1

            body = resp.json()
            check("Response has success=True", body.get("success") is True, str(body))
            project_id = body["data"]["id"]
            check("Project id is present", bool(project_id))
            check("Project status is created", body["data"].get("status") == "created")

            # ------------------------------------------------------------------
            # 3. Analyze the project
            # ------------------------------------------------------------------
            print("\n--- 3. Analyze project ---")
            resp = client.post(f"/api/v1/projects/{project_id}/analyze")
            check(
                "POST /api/v1/projects/{id}/analyze returns 200",
                resp.status_code == 200,
                str(resp.text),
            )
            if resp.status_code != 200:
                print(f"  Response body: {resp.text}")
            else:
                analysis_data = resp.json()
                check(
                    "Analysis response has success=True",
                    analysis_data.get("success") is True,
                )
                summary = analysis_data.get("data", {}).get("intelligence_summary", {})
                check(
                    "Analysis summary has findings_count", "findings_count" in summary
                )
                check(
                    "Analysis summary has recommendations_count",
                    "recommendations_count" in summary,
                )
                check(
                    "Analysis summary has insights_count", "insights_count" in summary
                )
                check(
                    "Analysis summary has confidence",
                    summary.get("confidence") is not None,
                )

            # ------------------------------------------------------------------
            # 4. Get context
            # ------------------------------------------------------------------
            print("\n--- 4. Get context ---")
            resp = client.get(f"/api/v1/projects/{project_id}/context")
            check(
                "GET /api/v1/projects/{id}/context returns 200",
                resp.status_code == 200,
                str(resp.text),
            )
            if resp.status_code == 200:
                ctx = resp.json()
                check("Context response has success=True", ctx.get("success") is True)
                ctx_data = ctx.get("data", {})
                check(
                    "Context has project_view", ctx_data.get("project_view") is not None
                )
                check(
                    "Context has technology_view",
                    ctx_data.get("technology_view") is not None,
                )
                if ctx_data.get("technology_view"):
                    import json

                    tech_view = json.loads(ctx_data["technology_view"])
                    check(
                        "Context technology mentions Java 8",
                        any("Java 8" in str(t) for t in tech_view),
                    )
                    check(
                        "Context technology mentions Java 17",
                        any("Java 17" in str(t) for t in tech_view),
                    )
                check("Context has id", bool(ctx_data.get("id")))

            # ------------------------------------------------------------------
            # 5. Get knowledge items
            # ------------------------------------------------------------------
            print("\n--- 5. Get knowledge items ---")
            resp = client.get(f"/api/v1/projects/{project_id}/knowledge")
            check(
                "GET /api/v1/projects/{id}/knowledge returns 200",
                resp.status_code == 200,
                str(resp.text),
            )
            if resp.status_code == 200:
                kn = resp.json()
                check("Knowledge response has success=True", kn.get("success") is True)
                kn_items = kn.get("data", {}).get("items", [])
                check("Knowledge items is a list", isinstance(kn_items, list))
                check(
                    "Knowledge response has total field", "total" in kn.get("data", {})
                )

            # ------------------------------------------------------------------
            # 6. Get latest intelligence
            # ------------------------------------------------------------------
            print("\n--- 6. Get latest intelligence ---")
            resp = client.get(f"/api/v1/projects/{project_id}/intelligence/latest")
            check(
                "GET /api/v1/projects/{id}/intelligence/latest returns 200",
                resp.status_code == 200,
                str(resp.text),
            )
            if resp.status_code != 200:
                print(f"  Response body: {resp.text}")
            else:
                intel = resp.json()
                check(
                    "Intelligence response has success=True",
                    intel.get("success") is True,
                )
                intel_data = intel.get("data", {})
                check(
                    "Intelligence has findings", intel_data.get("findings") is not None
                )
                check(
                    "Intelligence has recommendations",
                    intel_data.get("recommendations") is not None,
                )
                check(
                    "Intelligence has insights", intel_data.get("insights") is not None
                )
                check(
                    "Intelligence has risk_assessment",
                    intel_data.get("risk_assessment") is not None,
                )
                check(
                    "Intelligence has project_id matching",
                    intel_data.get("project_id") == project_id,
                )

            print("\n" + "=" * 70)
            print(f"RESULTS:  {PASS} passed,  {FAIL} failed")
            print("=" * 70)

    except Exception as exc:
        print(f"\n[UNEXPECTED ERROR] {exc}")
        traceback.print_exc()
        FAIL += 1

    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
