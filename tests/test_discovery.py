from migration_intelligence.services.discovery import (
    detect_language_from_extension,
    detect_language_from_shebang,
    detect_technologies_from_content,
    discover_technologies,
    extract_versions,
)


class TestDetectLanguageFromExtension:
    def test_python(self):
        obs = detect_language_from_extension("main.py")
        assert obs is not None
        assert obs.technology_name == "Python"
        assert obs.technology_category == "programming_language"
        assert obs.detection_method == "file_extension"
        assert obs.confidence == "high"

    def test_javascript(self):
        obs = detect_language_from_extension("app.js")
        assert obs is not None
        assert obs.technology_name == "JavaScript"

    def test_java(self):
        obs = detect_language_from_extension("App.java")
        assert obs is not None
        assert obs.technology_name == "Java"

    def test_unknown_extension(self):
        obs = detect_language_from_extension("data.xyz")
        assert obs is None

    def test_no_extension(self):
        obs = detect_language_from_extension("Makefile")
        assert obs is None

    def test_none_input(self):
        obs = detect_language_from_extension(None)
        assert obs is None


class TestDetectLanguageFromShebang:
    def test_python_shebang(self):
        obs = detect_language_from_shebang("#!/usr/bin/python", None)
        assert obs is not None
        assert obs.technology_name == "Python"
        assert obs.detection_method == "shebang"
        assert obs.confidence == "high"

    def test_bash_shebang(self):
        obs = detect_language_from_shebang("#!/bin/bash\n echo hello", None)
        assert obs is not None
        assert obs.technology_name == "Bash"

    def test_node_shebang(self):
        obs = detect_language_from_shebang("#!/usr/bin/env node", None)
        assert obs is not None
        assert obs.technology_name == "Node.js"
        assert obs.technology_category == "runtime"

    def test_no_shebang(self):
        content = "print('hello')"
        obs = detect_language_from_shebang(content, None)
        assert obs is None

    def test_empty_content(self):
        obs = detect_language_from_shebang("", None)
        assert obs is None


class TestDetectTechnologiesFromContent:
    def test_django_detected(self):
        content = "import django\nfrom django.urls import path\n"
        obs = detect_technologies_from_content(content, "views.py")
        names = [o.technology_name for o in obs]
        assert "Django" in names
        django = next(o for o in obs if o.technology_name == "Django")
        assert django.technology_category == "framework"
        assert django.confidence == "medium"

    def test_multiple_technologies(self):
        content = """
        import pandas as pd
        from flask import Flask
        import requests
        """
        obs = detect_technologies_from_content(content, "app.py")
        names = [o.technology_name for o in obs]
        assert "pandas" in names
        assert "Flask" in names
        assert "requests" in names

    def test_empty_content(self):
        obs = detect_technologies_from_content("", None)
        assert obs == []

    def test_no_known_technologies(self):
        content = "Some random text without known dependencies"
        obs = detect_technologies_from_content(content, None)
        assert obs == []


class TestExtractVersions:
    def test_version_label_found(self):
        content = 'version = "1.2.3"'
        obs = extract_versions(content, "setup.py")
        assert len(obs) >= 1
        ver = next(o for o in obs if o.version == "1.2.3")
        assert ver.detection_method == "version_label"
        assert ver.confidence == "high"

    def test_version_label_v_prefix(self):
        content = "VERSION=2.0.0"
        obs = extract_versions(content, None)
        assert any(o.version == "2.0.0" for o in obs)

    def test_semantic_version_detected(self):
        content = "depends on library >= 4.5.6"
        obs = extract_versions(content, None)
        assert any(o.version == "4.5.6" for o in obs)

    def test_no_versions(self):
        content = "plain text without any numbers"
        obs = extract_versions(content, None)
        assert obs == []


class TestDiscoverTechnologies:
    def test_python_file_detected(self):
        result = discover_technologies(
            content="print('hello')\n",
            artifact_category="source",
            source_reference="main.py",
        )
        obs_names = [o.technology_name for o in result.observations]
        assert "Python" in obs_names
        assert result.artifact_category == "source"
        assert result.source_reference == "main.py"
        assert result.discovered_at is not None

    def test_shebang_language_detected(self):
        content = "#!/usr/bin/env node\nconsole.log('hello');"
        result = discover_technologies(
            content=content,
            artifact_category="source",
            source_reference="app.js",
        )
        obs_names = [o.technology_name for o in result.observations]
        assert "JavaScript" in obs_names
        assert "Node.js" in obs_names

    def test_framework_and_version_detected(self):
        content = """#!/usr/bin/env python
import django
VERSION = "4.2.0"
"""
        result = discover_technologies(
            content=content,
            artifact_category="source",
            source_reference="manage.py",
        )
        obs_names = [o.technology_name for o in result.observations]
        assert "Python" in obs_names
        assert "Django" in obs_names
        versions = [o.version for o in result.observations if o.version]
        assert "4.2.0" in versions

    def test_empty_content_returns_extension_only(self):
        result = discover_technologies(
            content="",
            artifact_category="source",
            source_reference="empty.py",
        )
        obs_names = [o.technology_name for o in result.observations]
        assert "Python" in obs_names
        assert len(result.observations) >= 1

    def test_no_source_reference(self):
        result = discover_technologies(
            content="random content without technologies",
            artifact_category="documentation",
        )
        assert result.source_reference is None
        assert result.observations == []

    def test_all_confidence_levels_present(self):
        content = 'version = "3.0.0"\nimport fastapi\n'
        result = discover_technologies(
            content=content,
            artifact_category="source",
            source_reference="app.py",
        )
        confidences = {o.confidence for o in result.observations}
        assert "high" in confidences
        assert "medium" in confidences

    def test_config_artifact_no_extension(self):
        content = "POSTGRES_HOST=localhost\nREDIS_URL=redis://localhost\n"
        result = discover_technologies(
            content=content,
            artifact_category="configuration",
        )
        assert result.artifact_category == "configuration"
