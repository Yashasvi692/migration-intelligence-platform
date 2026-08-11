from migration_intelligence.services.dependency import (
    analyze_dependencies,
    extract_import_dependencies,
    extract_java_imports,
    extract_javascript_imports,
    extract_manifest_dependencies,
    extract_python_imports,
)


class TestExtractPythonImports:
    def test_import_os(self):
        content = "import os\nimport sys"
        obs = extract_python_imports(content, "main.py")
        targets = {o.target_component for o in obs}
        assert "os" in targets
        assert "sys" in targets

    def test_from_import_django(self):
        content = "from django.urls import path"
        obs = extract_python_imports(content, "urls.py")
        targets = {o.target_component for o in obs}
        assert "Django" in targets

    def test_from_import_flask(self):
        content = "from flask import Flask"
        obs = extract_python_imports(content, "app.py")
        targets = {o.target_component for o in obs}
        assert "Flask" in targets

    def test_multiple_imports(self):
        content = """
import os
from flask import Flask
import pandas as pd
from django.urls import path
"""
        obs = extract_python_imports(content, "app.py")
        targets = {o.target_component for o in obs}
        assert "os" in targets
        assert "Flask" in targets
        assert "Django" in targets
        assert "pandas" in targets

    def test_empty_content(self):
        obs = extract_python_imports("", "main.py")
        assert obs == []

    def test_no_imports(self):
        content = "x = 1\nprint('hello')"
        obs = extract_python_imports(content, "main.py")
        assert obs == []

    def test_known_tech_has_high_confidence(self):
        content = "from fastapi import FastAPI"
        obs = extract_python_imports(content, "app.py")
        fastapi = next(o for o in obs if o.target_component == "FastAPI")
        assert fastapi.confidence == "high"
        assert fastapi.dependency_type == "import"

    def test_unknown_library_has_medium_confidence(self):
        content = "import some_obscure_package"
        obs = extract_python_imports(content, "main.py")
        assert any(o.target_component == "some_obscure_package" for o in obs)
        pkg = next(o for o in obs if o.target_component == "some_obscure_package")
        assert pkg.confidence == "medium"
        assert pkg.category == "library"


class TestExtractJavaImports:
    def test_java_util_import(self):
        content = "import java.util.List;"
        obs = extract_java_imports(content, "App.java")
        targets = {o.target_component for o in obs}
        assert "java" in targets

    def test_spring_import_detected(self):
        content = "import org.springframework.web.bind.annotation.GetMapping;"
        obs = extract_java_imports(content, "Controller.java")
        targets = {o.target_component for o in obs}
        assert "Spring" in targets

    def test_static_import(self):
        content = "import static org.junit.jupiter.api.Assertions.assertEquals;"
        obs = extract_java_imports(content, "Test.java")
        targets = {o.target_component for o in obs}
        assert "junit" in targets or "JUnit" in targets

    def test_multiple_imports(self):
        content = """
import java.util.List;
import java.util.ArrayList;
import org.springframework.boot.SpringApplication;
"""
        obs = extract_java_imports(content, "App.java")
        assert len(obs) >= 3

    def test_no_imports(self):
        obs = extract_java_imports("public class App {}", "App.java")
        assert obs == []


class TestExtractJavaScriptImports:
    def test_require_express(self):
        content = "const express = require('express');"
        obs = extract_javascript_imports(content, "server.js")
        targets = {o.target_component for o in obs}
        assert "Express" in targets

    def test_import_react(self):
        content = "import React from 'react';"
        obs = extract_javascript_imports(content, "App.jsx")
        targets = {o.target_component for o in obs}
        assert "React" in targets

    def test_import_with_destructure(self):
        content = "import { useState } from 'react';"
        obs = extract_javascript_imports(content, "App.jsx")
        targets = {o.target_component for o in obs}
        assert "React" in targets

    def test_multiple_requires(self):
        content = """
const express = require('express');
const axios = require('axios');
const lodash = require('lodash');
"""
        obs = extract_javascript_imports(content, "server.js")
        targets = {o.target_component for o in obs}
        assert "Express" in targets
        assert "Axios" in targets
        assert "Lodash" in targets

    def test_no_imports(self):
        obs = extract_javascript_imports("var x = 1;", "app.js")
        assert obs == []

    def test_empty_content(self):
        obs = extract_javascript_imports("", "app.js")
        assert obs == []


class TestExtractImportDependencies:
    def test_python_file_routes_correctly(self):
        content = "from flask import Flask"
        obs = extract_import_dependencies(content, "app.py")
        assert any(o.target_component == "Flask" for o in obs)

    def test_java_file_routes_correctly(self):
        content = "import org.springframework.boot.SpringApplication;"
        obs = extract_import_dependencies(content, "App.java")
        assert any(o.target_component == "Spring" for o in obs)

    def test_javascript_file_routes_correctly(self):
        content = "const express = require('express');"
        obs = extract_import_dependencies(content, "server.js")
        assert any(o.target_component == "Express" for o in obs)

    def test_unknown_extension_returns_empty(self):
        content = "import something"
        obs = extract_import_dependencies(content, "data.txt")
        assert obs == []

    def test_no_source_reference_returns_empty(self):
        content = "from flask import Flask"
        obs = extract_import_dependencies(content, None)
        assert obs == []


class TestExtractManifestDependencies:
    def test_requirements_txt_flask(self):
        content = "flask>=2.0.0\nrequests==2.28.0"
        obs = extract_manifest_dependencies(content, "requirements.txt")
        targets = {o.target_component for o in obs}
        assert "Flask" in targets
        flask = next(o for o in obs if o.target_component == "Flask")
        assert flask.version_specifier == ">=2.0.0"
        assert flask.confidence == "high"
        assert flask.dependency_type == "manifest"

    def test_requirements_txt_no_version(self):
        content = "numpy\npandas"
        obs = extract_manifest_dependencies(content, "requirements.txt")
        targets = {o.target_component for o in obs}
        assert "pandas" in targets

    def test_empty_content(self):
        obs = extract_manifest_dependencies("", "requirements.txt")
        assert obs == []

    def test_no_source_reference(self):
        obs = extract_manifest_dependencies("flask>=2.0.0", None)
        assert obs == []

    def test_comments_and_blank_lines_ignored(self):
        content = "# This is a comment\n\nflask>=2.0.0\n\n"
        obs = extract_manifest_dependencies(content, "requirements.txt")
        assert any(o.target_component == "Flask" for o in obs)

    def test_unknown_package_in_manifest(self):
        content = "obscure-package==1.0.0"
        obs = extract_manifest_dependencies(content, "requirements.txt")
        assert any(o.target_component == "obscure-package" for o in obs)
        pkg = next(o for o in obs if o.target_component == "obscure-package")
        assert pkg.category == "library"


class TestAnalyzeDependencies:
    def test_python_with_imports(self):
        content = """
import os
from flask import Flask
from django.urls import path
"""
        result = analyze_dependencies(
            content=content,
            artifact_category="source",
            source_reference="app.py",
        )
        targets = {d.target_component for d in result.dependencies}
        assert "Flask" in targets
        assert "Django" in targets
        assert "os" in targets
        assert result.artifact_category == "source"
        assert result.source_reference == "app.py"
        assert result.analyzed_at is not None

    def test_javascript_with_requires(self):
        content = """
const express = require('express');
const axios = require('axios');
"""
        result = analyze_dependencies(
            content=content,
            artifact_category="source",
            source_reference="server.js",
        )
        targets = {d.target_component for d in result.dependencies}
        assert "Express" in targets
        assert "Axios" in targets

    def test_java_with_spring_imports(self):
        content = """
package com.example;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.EnableAutoConfiguration;
"""
        result = analyze_dependencies(
            content=content,
            artifact_category="source",
            source_reference="Application.java",
        )
        targets = {d.target_component for d in result.dependencies}
        assert "Spring" in targets

    def test_no_dependencies(self):
        content = "just some text without any imports"
        result = analyze_dependencies(
            content=content,
            artifact_category="documentation",
            source_reference="readme.md",
        )
        assert result.dependencies == []

    def test_no_source_reference_returns_empty_deps(self):
        content = "import flask"
        result = analyze_dependencies(
            content=content,
            artifact_category="source",
        )
        assert result.source_reference is None
        assert result.dependencies == []

    def test_manifest_dependencies_extracted(self):
        content = "flask>=2.0.0\nrequests==2.28.0\n"
        result = analyze_dependencies(
            content=content,
            artifact_category="dependency",
            source_reference="requirements.txt",
        )
        targets = {d.target_component for d in result.dependencies}
        assert "Flask" in targets
        assert "requests" in targets
        flask = next(d for d in result.dependencies if d.target_component == "Flask")
        assert flask.version_specifier == ">=2.0.0"

    def test_confidence_levels_present(self):
        content = """
from flask import Flask
import some_unknown_package
"""
        result = analyze_dependencies(
            content=content,
            artifact_category="source",
            source_reference="app.py",
        )
        confidences = {d.confidence for d in result.dependencies}
        assert "high" in confidences
        assert "medium" in confidences

    def test_source_component_is_basename(self):
        content = "from flask import Flask"
        result = analyze_dependencies(
            content=content,
            artifact_category="source",
            source_reference="/path/to/app.py",
        )
        for d in result.dependencies:
            assert d.source_component == "app.py"

    def test_dependency_categories_set_correctly(self):
        content = """
from django.urls import path
import os
"""
        result = analyze_dependencies(
            content=content,
            artifact_category="source",
            source_reference="app.py",
        )
        cats = {d.target_component: d.category for d in result.dependencies}
        assert cats.get("Django") == "framework"
        assert cats.get("os") == "library"
