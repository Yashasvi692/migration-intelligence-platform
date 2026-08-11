import os
import re
from datetime import datetime, timezone

from migration_intelligence.schemas.dependency import (
    DependencyAnalysisResult,
    DependencyObservation,
)
from migration_intelligence.services.discovery import DEPENDENCY_PATTERNS

PYTHON_IMPORT = re.compile(
    r"^import\s+(\w+(?:\.\w+)*)",
    re.MULTILINE,
)
PYTHON_FROM_IMPORT = re.compile(
    r"^from\s+(\w+(?:\.\w+)*)\s+import",
    re.MULTILINE,
)
JAVA_IMPORT = re.compile(
    r"^import\s+(?:static\s+)?(\w+(?:\.\w+)+)\s*;",
    re.MULTILINE,
)
JS_REQUIRE = re.compile(
    r"(?:const|let|var)\s+\w+\s*=\s*require\s*\(\s*['\"]([^'\"]+)['\"]\s*\)",
)
JS_IMPORT_FROM = re.compile(
    r"import\s+(?:\{[^}]*\}|\w+\s*,?\s*)\s*from\s*['\"]([^'\"]+)['\"]",
)
MANIFEST_LINE = re.compile(
    r"^\s*([\w\-.]+)\s*(?:([><=!~]+)\s*([\w.*]+))?\s*(?:#.*)?$",
    re.MULTILINE,
)


def _known_tech(name: str) -> tuple[str, str, str] | None:
    key = name.lower()
    return DEPENDENCY_PATTERNS.get(key)


def _find_matching_tech(import_path: str) -> tuple[str, str, str] | None:
    result = _known_tech(import_path)
    if result:
        return result
    top = import_path.split(".")[0].split("/")[0].split("\\")[0]
    result = _known_tech(top)
    if result:
        return result
    for segment in import_path.split("."):
        for key, value in DEPENDENCY_PATTERNS.items():
            if key in segment.lower():
                return value
    return None


def _top_level(name: str) -> str:
    return name.split(".")[0].split("/")[0].split("\\")[0]


def _make_obs(
    source_component: str,
    target_component: str,
    dependency_type: str,
    category: str,
    confidence: str,
    source_reference: str | None,
    evidence: str,
    version_specifier: str | None = None,
) -> DependencyObservation:
    return DependencyObservation(
        source_component=source_component,
        target_component=target_component,
        dependency_type=dependency_type,
        category=category,
        confidence=confidence,
        version_specifier=version_specifier,
        source_reference=source_reference,
        evidence=evidence,
    )


def _source_name(source_reference: str | None) -> str:
    if source_reference:
        return os.path.basename(source_reference)
    return "unknown"


def _import_observations(
    content: str,
    source_reference: str | None,
    pattern: re.Pattern,
    import_style: str,
) -> list[DependencyObservation]:
    obs: list[DependencyObservation] = []
    src = _source_name(source_reference)

    for match in pattern.finditer(content):
        full = match.group(1)
        name = _top_level(full)
        tech = _find_matching_tech(full)
        if tech:
            canonical, cat, _ = tech
            obs.append(
                _make_obs(
                    source_component=src,
                    target_component=canonical,
                    dependency_type="import",
                    category=cat,
                    confidence="high",
                    source_reference=source_reference,
                    evidence=f"{import_style}: {match.group(0)}",
                )
            )
        else:
            obs.append(
                _make_obs(
                    source_component=src,
                    target_component=name,
                    dependency_type="import",
                    category="library",
                    confidence="medium",
                    source_reference=source_reference,
                    evidence=f"{import_style}: {match.group(0)}",
                )
            )

    return obs


def extract_python_imports(
    content: str,
    source_reference: str | None,
) -> list[DependencyObservation]:
    obs = _import_observations(
        content, source_reference, PYTHON_IMPORT, "Python import"
    )
    obs += _import_observations(
        content, source_reference, PYTHON_FROM_IMPORT, "Python from-import"
    )
    return obs


def extract_java_imports(
    content: str,
    source_reference: str | None,
) -> list[DependencyObservation]:
    return _import_observations(content, source_reference, JAVA_IMPORT, "Java import")


def extract_javascript_imports(
    content: str,
    source_reference: str | None,
) -> list[DependencyObservation]:
    obs = _import_observations(
        content, source_reference, JS_REQUIRE, "JavaScript require"
    )
    obs += _import_observations(
        content, source_reference, JS_IMPORT_FROM, "JavaScript import"
    )
    return obs


def extract_import_dependencies(
    content: str,
    source_reference: str | None,
) -> list[DependencyObservation]:
    if not source_reference:
        return []
    lower = source_reference.lower()
    if lower.endswith(".py"):
        return extract_python_imports(content, source_reference)
    if lower.endswith(".java"):
        return extract_java_imports(content, source_reference)
    if lower.endswith((".js", ".jsx", ".ts", ".tsx")):
        return extract_javascript_imports(content, source_reference)
    return []


def extract_manifest_dependencies(
    content: str,
    source_reference: str | None,
) -> list[DependencyObservation]:
    obs: list[DependencyObservation] = []
    if not source_reference:
        return obs
    src = _source_name(source_reference)
    lower = source_reference.lower()

    for match in MANIFEST_LINE.finditer(content):
        pkg = match.group(1)
        operator = match.group(2)
        ver = match.group(3)

        ver_spec = f"{operator}{ver}" if operator and ver else None

        tech = _known_tech(pkg)
        if tech:
            canonical, cat, _ = tech
            obs.append(
                _make_obs(
                    source_component=src,
                    target_component=canonical,
                    dependency_type="manifest",
                    category=cat,
                    confidence="high",
                    source_reference=source_reference,
                    evidence=f"Manifest dependency: {pkg}{' ' + operator + ' ' + ver if ver else ''}",
                    version_specifier=ver_spec,
                )
            )
        else:
            obs.append(
                _make_obs(
                    source_component=src,
                    target_component=pkg,
                    dependency_type="manifest",
                    category="library",
                    confidence="high",
                    source_reference=source_reference,
                    evidence=f"Manifest dependency: {pkg}{' ' + operator + ' ' + ver if ver else ''}",
                    version_specifier=ver_spec,
                )
            )

    package_json = re.compile(
        r'"(?:dependencies|devDependencies|peerDependencies)"\s*:\s*\{',
    )
    pkg_entry = re.compile(
        r'"([\w@][^"]*)"\s*:\s*"([^"]+)"',
    )

    in_deps = bool(package_json.search(content[:500]))

    if in_deps:
        for match in pkg_entry.finditer(content):
            pkg = match.group(1)
            ver = match.group(2)
            name = _top_level(pkg)
            tech = _known_tech(name)
            if tech:
                canonical, cat, _ = tech
                obs.append(
                    _make_obs(
                        source_component=src,
                        target_component=canonical,
                        dependency_type="manifest",
                        category=cat,
                        confidence="high",
                        source_reference=source_reference,
                        evidence=f"Package.json dependency: {pkg} @ {ver}",
                        version_specifier=ver,
                    )
                )
            else:
                obs.append(
                    _make_obs(
                        source_component=src,
                        target_component=name,
                        dependency_type="manifest",
                        category="library",
                        confidence="high",
                        source_reference=source_reference,
                        evidence=f"Package.json dependency: {pkg} @ {ver}",
                        version_specifier=ver,
                    )
                )

    return obs


def analyze_dependencies(
    content: str,
    artifact_category: str,
    *,
    source_reference: str | None = None,
) -> DependencyAnalysisResult:
    deps: list[DependencyObservation] = []

    import_deps = extract_import_dependencies(content, source_reference)
    deps.extend(import_deps)

    manifest_deps = extract_manifest_dependencies(content, source_reference)
    deps.extend(manifest_deps)

    seen = set()
    unique: list[DependencyObservation] = []
    for d in deps:
        key = (d.target_component, d.dependency_type, d.version_specifier)
        if key not in seen:
            seen.add(key)
            unique.append(d)

    return DependencyAnalysisResult(
        dependencies=unique,
        artifact_category=artifact_category,
        source_reference=source_reference,
        analyzed_at=datetime.now(timezone.utc),
    )
