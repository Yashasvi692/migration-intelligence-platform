from migration_intelligence.services.config import (
    extract_configuration,
    parse_env_content,
    parse_ini_content,
    parse_properties,
)
from migration_intelligence.services.dependency import (
    analyze_dependencies,
    extract_import_dependencies,
    extract_manifest_dependencies,
    extract_python_imports,
)
from migration_intelligence.services.discovery import (
    detect_language_from_extension,
    detect_language_from_shebang,
    detect_technologies_from_content,
    discover_technologies,
    extract_versions,
)


class TestDiscoveryEdgeCases:
    def test_shebang_with_spaces(self):
        obs = detect_language_from_shebang("#!/usr/bin/env python", None)
        assert obs is not None
        assert obs.technology_name == "Python"

    def test_shebang_with_full_path(self):
        obs = detect_language_from_shebang("#!/usr/local/bin/node", None)
        assert obs is not None
        assert obs.technology_name == "Node.js"

    def test_content_detection_no_duplicates(self):
        content = "import django\nfrom django.urls import path\nimport django"
        obs = detect_technologies_from_content(content, "app.py")
        names = [o.technology_name for o in obs]
        assert names.count("Django") == 1

    def test_version_deduplication(self):
        content = 'version = "1.2.3"\nVERSION=1.2.3\nv=1.2.3'
        obs = extract_versions(content, "setup.py")
        versions = [o.version for o in obs if o.detection_method == "version_label"]
        assert len(versions) >= 1

    def test_unknown_extension_none(self):
        assert detect_language_from_extension("data.xyz") is None

    def test_shebang_empty_content(self):
        assert detect_language_from_shebang("", None) is None

    def test_shebang_no_match(self):
        assert detect_language_from_shebang("#!/usr/bin/foo", None) is None

    def test_version_in_url_not_extracted_as_semver(self):
        content = "https://example.com/download/1.2.3/file.tar.gz"
        obs = extract_versions(content, "README.md")
        version_labels = [o for o in obs if o.detection_method == "version_label"]
        assert len(version_labels) == 0

    def test_discover_no_source_reference_no_content(self):
        result = discover_technologies("", "documentation")
        assert result.observations == []

    def test_discover_with_bom(self):
        content = "\ufeffprint('hello')"
        result = discover_technologies(content, "source", source_reference="main.py")
        names = [o.technology_name for o in result.observations]
        assert "Python" in names


class TestDependencyEdgeCases:
    def test_python_relative_import(self):
        content = "from .utils import helper"
        obs = extract_python_imports(content, "app.py")
        assert obs == []

    def test_python_alias_import(self):
        content = "import pandas as pd"
        obs = extract_python_imports(content, "app.py")
        assert any(o.target_component == "pandas" for o in obs)

    def test_java_wildcard_import(self):
        content = "import java.util.*;"
        obs = extract_import_dependencies(content, "App.java")
        assert obs == []

    def test_javascript_dynamic_require(self):
        content = "const mod = require(`./${name}`);"
        obs = extract_import_dependencies(content, "server.js")
        targets = {o.target_component for o in obs}
        assert len(targets) == 0

    def test_javascript_import_default(self):
        content = "import express from 'express';"
        obs = extract_import_dependencies(content, "server.js")
        assert any(o.target_component == "Express" for o in obs)

    def test_manifest_mixed_format(self):
        content = "# requirements\nflask>=2.0.0\nnumpy\n# dev\npytest>=7.0"
        obs = extract_manifest_dependencies(content, "requirements.txt")
        targets = {o.target_component for o in obs}
        assert "Flask" in targets
        assert "NumPy" in targets

    def test_manifest_pip_compile_style(self):
        content = "flask==2.0.0\n    # via something\nrequests==2.28.0\n    # via flask"
        obs = extract_manifest_dependencies(content, "requirements.txt")
        targets = {o.target_component for o in obs}
        assert "Flask" in targets

    def test_manifest_unknown_source_no_deps(self):
        assert extract_manifest_dependencies("flask", None) == []

    def test_import_no_source_ref(self):
        assert extract_import_dependencies("import flask", None) == []

    def test_java_multiline_imports(self):
        content = "import org.springframework.boot.SpringApplication;\nimport org.springframework.context.annotation.*;"
        result = analyze_dependencies(content, "source", source_reference="App.java")
        assert any(d.target_component == "Spring" for d in result.dependencies)

    def test_dedup_same_dependency(self):
        content = "import os\nimport os"
        result = analyze_dependencies(content, "source", source_reference="app.py")
        os_deps = [d for d in result.dependencies if d.target_component == "os"]
        assert len(os_deps) == 1


class TestConfigEdgeCases:
    def test_env_export_with_spaces(self):
        content = "export APP_NAME=My App"
        settings = parse_env_content(content, ".env")
        assert any(s.key == "APP_NAME" for s in settings)

    def test_env_no_value(self):
        content = "DEBUG="
        settings = parse_env_content(content, ".env")
        assert any(s.key == "DEBUG" for s in settings)

    def test_properties_with_spaces_in_value(self):
        settings = parse_properties("app.name = My Application", "app.properties")
        assert len(settings) == 1
        assert settings[0].key == "app.name"

    def test_properties_empty_value(self):
        settings = parse_properties("app.name=", "app.properties")
        assert settings[0].value == ""

    def test_ini_malformed_line(self):
        content = "[section]\nkey=value\nbroken\nother=val"
        settings = parse_ini_content(content, "config.ini")
        assert len(settings) == 2

    def test_config_no_source_reference_fallback(self):
        result = extract_configuration("key=value", "configuration")
        assert result.file_type == "unknown"
        assert len(result.settings) == 1

    def test_config_unrecognised_extension(self):
        result = extract_configuration(
            "key=value", "configuration", source_reference="data.custom"
        )
        assert result.file_type == "unknown"
        assert len(result.settings) == 1

    def test_env_empty_lines_and_comments(self):
        content = "\n\n# comment\n\nDB_HOST=localhost\n\n"
        settings = parse_env_content(content, ".env")
        assert len(settings) == 1
        assert settings[0].key == "DB_HOST"

    def test_config_empty_content(self):
        result = extract_configuration(
            "", "configuration", source_reference="app.properties"
        )
        assert result.settings == []

    def test_properties_url_as_value(self):
        settings = parse_properties(
            "api.url=https://example.com/api/v1", "app.properties"
        )
        assert settings[0].category == "endpoint"
