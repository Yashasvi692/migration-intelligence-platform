from __future__ import annotations

from dataclasses import dataclass

from migration_intelligence.schemas.compatibility import (
    ArchitectureCompatibilityResult,
    CompatibilityReport,
    DependencyCompatibilityResult,
    EnvironmentCompatibilityResult,
    TechnologyCompatibilityResult,
)

_KNOWN_COMPATIBLE: dict[tuple[str, str], bool] = {
    ("python", "python3"): True,
    ("java", "java17"): True,
    ("java", "java21"): True,
    ("javascript", "typescript"): True,
    ("flask", "fastapi"): True,
    ("django", "fastapi"): True,
    ("spring", "quarkus"): True,
    ("react", "nextjs"): True,
}

_KNOWN_INCOMPATIBLE: dict[tuple[str, str], str] = {
    ("python2", "python3"): "Python 2 reached EOL; migration required.",
    ("java8", "java21"): "Major version jump; check deprecated APIs.",
    ("jquery", "react"): "Fundamentally different paradigms.",
    ("mysql", "dynamodb"): "Relational to NoSQL — schema redesign needed.",
}

_BREAKING_DEPENDENCIES: dict[str, dict[str, str]] = {
    "django": {"3.0": "Dropped Python 3.6 support"},
    "spring": {"5.0": "Removed outdated modules"},
    "react": {"17.0": "Event delegation changes"},
    "tensorflow": {"2.0": "Major API redesign"},
}


@dataclass
class CompatibilityIssue:
    description: str
    severity: str = "warning"
    category: str = "general"


async def analyze_technology_compatibility(
    source_tech: str,
    target_tech: str,
) -> TechnologyCompatibilityResult:
    key = (source_tech.lower(), target_tech.lower())
    notes: list[str] = []

    if key in _KNOWN_INCOMPATIBLE:
        notes.append(_KNOWN_INCOMPATIBLE[key])
        return TechnologyCompatibilityResult(
            source_technology=source_tech,
            target_technology=target_tech,
            compatible=False,
            confidence="high",
            notes=notes,
        )

    if key in _KNOWN_COMPATIBLE:
        notes.append(f"{source_tech} is compatible with {target_tech}.")
        return TechnologyCompatibilityResult(
            source_technology=source_tech,
            target_technology=target_tech,
            compatible=True,
            confidence="high",
            notes=notes,
        )

    notes.append(f"No explicit compatibility data for {source_tech} -> {target_tech}.")
    return TechnologyCompatibilityResult(
        source_technology=source_tech,
        target_technology=target_tech,
        compatible=True,
        confidence="low",
        notes=notes,
    )


async def analyze_dependency_compatibility(
    dep_name: str,
    source_version: str | None = None,
    target_version: str | None = None,
) -> DependencyCompatibilityResult:
    notes: list[str] = []
    breaking = False

    if dep_name.lower() in _BREAKING_DEPENDENCIES:
        breaking_map = _BREAKING_DEPENDENCIES[dep_name.lower()]
        if source_version:
            for ver, note in breaking_map.items():
                if (
                    _version_compare(source_version, ver) < 0
                    and _version_compare(target_version or "0", ver) >= 0
                ):
                    notes.append(f"Breaking change: {note}")
                    breaking = True

    if not notes:
        notes.append(f"Dependency {dep_name} appears compatible.")

    return DependencyCompatibilityResult(
        dependency_name=dep_name,
        source_version=source_version,
        target_version=target_version or "",
        compatible=not breaking,
        breaking_change=breaking,
        notes=notes,
    )


async def analyze_architecture_compatibility(
    pattern_name: str,
) -> ArchitectureCompatibilityResult:
    notes: list[str] = []

    monolith_patterns = {"monolith", "monolithic", "layered"}
    modern_patterns = {"microservices", "event-driven", "cqrs", "hexagonal"}

    if pattern_name.lower() in monolith_patterns:
        notes.append(f"Pattern '{pattern_name}' may require redesign for target.")
        return ArchitectureCompatibilityResult(
            pattern_name=pattern_name,
            compatible=True,
            notes=notes,
        )

    if pattern_name.lower() in modern_patterns:
        notes.append(f"Pattern '{pattern_name}' is well-suited for migration.")

    return ArchitectureCompatibilityResult(
        pattern_name=pattern_name,
        compatible=True,
        notes=notes,
    )


async def analyze_environment_compatibility(
    runtime: str,
    source_value: str | None = None,
    target_value: str | None = None,
) -> EnvironmentCompatibilityResult:
    notes: list[str] = []

    if runtime.lower() in ("python", "node", "java"):
        if source_value and target_value:
            notes.append(f"Runtime {runtime}: {source_value} -> {target_value}.")
        else:
            notes.append(f"Runtime {runtime} environment is compatible.")

    return EnvironmentCompatibilityResult(
        runtime_name=runtime,
        source_value=source_value,
        target_value=target_value,
        compatible=True,
        notes=notes,
    )


async def generate_compatibility_report(
    source_tech: str,
    target_tech: str,
    *,
    dependencies: list[dict] | None = None,
    architecture_patterns: list[str] | None = None,
    runtimes: list[dict] | None = None,
) -> CompatibilityReport:
    tech_result = await analyze_technology_compatibility(source_tech, target_tech)

    dep_results: list[DependencyCompatibilityResult] = []
    for dep in dependencies or []:
        dep_result = await analyze_dependency_compatibility(
            dep.get("name", ""),
            source_version=dep.get("source_version"),
            target_version=dep.get("target_version"),
        )
        dep_results.append(dep_result)

    arch_results: list[ArchitectureCompatibilityResult] = []
    for pat in architecture_patterns or []:
        arch_result = await analyze_architecture_compatibility(pat)
        arch_results.append(arch_result)

    env_results: list[EnvironmentCompatibilityResult] = []
    for rt in runtimes or []:
        env_result = await analyze_environment_compatibility(
            rt.get("name", ""),
            source_value=rt.get("source_value"),
            target_value=rt.get("target_value"),
        )
        env_results.append(env_result)

    blocking: list[str] = []
    warnings: list[str] = []
    if not tech_result.compatible:
        blocking.extend(tech_result.notes)
    for d in dep_results:
        if d.breaking_change:
            warnings.extend(d.notes)
    for a in arch_results:
        if not a.compatible:
            warnings.extend(a.notes)

    overall = len(blocking) == 0

    return CompatibilityReport(
        technology_results=[tech_result],
        dependency_results=dep_results,
        architecture_results=arch_results,
        environment_results=env_results,
        overall_compatible=overall,
        blocking_issues=blocking,
        warnings=warnings,
        confidence="high" if overall else "medium",
    )


def _version_compare(v1: str, v2: str) -> int:
    try:
        parts1 = [int(x) for x in v1.split(".")]
        parts2 = [int(x) for x in v2.split(".")]
        for a, b in zip(parts1, parts2, strict=False):
            if a < b:
                return -1
            if a > b:
                return 1
        return 0
    except (ValueError, AttributeError):
        return 0
