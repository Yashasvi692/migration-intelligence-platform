import uuid

import pytest
from migration_intelligence.models.project import Project
from migration_intelligence.repositories.context import ContextRepository
from migration_intelligence.schemas.artifact import IntakeCreate
from migration_intelligence.services.config import (
    parse_env_content,
    parse_properties,
)
from migration_intelligence.services.dependency import analyze_dependencies
from migration_intelligence.services.discovery import discover_technologies
from migration_intelligence.services.intake import intake_artifact
from migration_intelligence.services.normalization import normalize_artifact
from migration_intelligence.services.versioning import get_version_history
from migration_intelligence.services.workflow import run_context_workflow

PYTHON_SOURCE = """import os
import json
from flask import Flask, request
from django.db import models

app = Flask(__name__)

@app.route("/")
def hello():
    return json.dumps({"hello": "world"})
"""

ENV_CONFIG = """DATABASE_URL=postgresql://localhost:5432/mydb
APP_ENV=production
LOG_LEVEL=debug
"""


@pytest.mark.asyncio
async def test_e2e_python_artifact_through_full_pipeline(db_session):
    project = Project(name="E2E Python")
    db_session.add(project)
    await db_session.commit()

    artifact = await intake_artifact(
        db_session,
        IntakeCreate(
            project_id=project.id,
            category="source",
            content=PYTHON_SOURCE,
            source_reference="app.py",
        ),
    )
    assert artifact is not None
    assert artifact.status.value == "pending"

    normalized = normalize_artifact(
        PYTHON_SOURCE,
        "source",
        source_reference="app.py",
    )
    assert normalized.encoding == "utf-8"
    assert normalized.detected_type == "plain"
    assert normalized.line_count > 0

    tech_result = discover_technologies(
        normalized.content, "source", source_reference="app.py"
    )
    assert len(tech_result.observations) > 0
    tech_names = [o.technology_name for o in tech_result.observations]

    dep_result = analyze_dependencies(
        normalized.content, "source", source_reference="app.py"
    )
    assert len(dep_result.dependencies) > 0
    dep_names = [d.target_component for d in dep_result.dependencies]

    env_result = parse_env_content(ENV_CONFIG, ".env")
    assert len(env_result) > 0

    tech_json = [
        {
            "technology_name": t.technology_name,
            "technology_category": t.technology_category,
            "version": t.version,
            "detection_method": t.detection_method,
            "confidence": t.confidence,
        }
        for t in tech_result.observations
    ]
    dep_json = [
        {
            "source_component": d.source_component,
            "target_component": d.target_component,
            "dependency_type": d.dependency_type,
            "category": d.category,
            "confidence": d.confidence,
        }
        for d in dep_result.dependencies
    ]
    config_json = [
        {
            "key": s.key,
            "value": s.value,
            "category": s.category,
        }
        for s in env_result
    ]

    import json as _json

    data = {
        "project_id": str(project.id),
        "technology_view": _json.dumps(tech_json),
        "version_view": "[]",
        "dependency_view": _json.dumps(dep_json),
        "configuration_view": _json.dumps(config_json),
        "infrastructure_view": "[]",
        "architecture_view": "[]",
    }

    repo = ContextRepository(db_session)
    result = await run_context_workflow(data, context_repo=repo)

    assert result.schema_valid is True
    assert result.context_id is not None
    assert result.context_id != uuid.UUID("00000000-0000-0000-0000-000000000000")
    assert result.version_number == 1
    assert result.scoring.get("completeness_score", 0) > 0

    stored = await repo.get(result.context_id)
    assert stored is not None
    assert stored.project_id == project.id
    assert stored.technology_view is not None
    assert stored.dependency_view is not None
    assert stored.configuration_view is not None

    for name in tech_names:
        assert name in stored.technology_view

    for name in dep_names:
        assert name in stored.dependency_view

    history = await get_version_history(result.context_id, context_repo=repo)
    assert len(history) == 1


@pytest.mark.asyncio
async def test_e2e_artifact_normalize_extract_persist_cycle(db_session):
    project = Project(name="E2E Cycle")
    db_session.add(project)
    await db_session.commit()

    prop_content = "server.port=8080\napp.name=MyApp\n"
    prop_result = parse_properties(prop_content, "app.properties")
    assert len(prop_result) == 2

    prop_json = [
        {"key": s.key, "value": s.value, "category": s.category} for s in prop_result
    ]

    import json as _json

    data = {
        "project_id": str(project.id),
        "technology_view": "[]",
        "version_view": "[]",
        "dependency_view": "[]",
        "configuration_view": _json.dumps(prop_json),
        "infrastructure_view": "[]",
        "architecture_view": "[]",
    }

    repo = ContextRepository(db_session)
    result = await run_context_workflow(data, context_repo=repo)

    assert result.schema_valid is True
    assert result.context_id is not None

    stored = await repo.get(result.context_id)
    assert stored is not None
    assert "8080" in stored.configuration_view
    assert "MyApp" in stored.configuration_view

    data2 = {
        "project_id": str(project.id),
        "technology_view": _json.dumps(
            [
                {
                    "technology_name": "Python",
                    "technology_category": "programming_language",
                    "version": "3.12",
                    "detection_method": "shebang",
                    "confidence": "high",
                }
            ]
        ),
        "version_view": _json.dumps(
            [
                {
                    "technology_name": "Python",
                    "version": "3.12",
                }
            ]
        ),
        "dependency_view": "[]",
        "configuration_view": _json.dumps(prop_json),
        "infrastructure_view": "[]",
        "architecture_view": "[]",
    }
    result2 = await run_context_workflow(
        data2, context_repo=repo, existing_context_id=result.context_id
    )
    assert result2.schema_valid is True
    assert result2.version_number == 2

    stored2 = await repo.get(result.context_id)
    assert stored2 is not None
    assert "Python" in stored2.technology_view

    history = await get_version_history(result.context_id, context_repo=repo)
    assert len(history) == 2
