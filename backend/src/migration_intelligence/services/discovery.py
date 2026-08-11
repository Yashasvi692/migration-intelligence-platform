import re
from datetime import datetime, timezone

from migration_intelligence.schemas.discovery import (
    TechnologyDiscoveryResult,
    TechnologyObservation,
)

LANGUAGE_EXTENSIONS: dict[str, tuple[str, str]] = {
    ".py": ("Python", "programming_language"),
    ".js": ("JavaScript", "programming_language"),
    ".jsx": ("JSX", "programming_language"),
    ".ts": ("TypeScript", "programming_language"),
    ".tsx": ("TypeScript", "programming_language"),
    ".java": ("Java", "programming_language"),
    ".cs": ("C#", "programming_language"),
    ".go": ("Go", "programming_language"),
    ".rs": ("Rust", "programming_language"),
    ".rb": ("Ruby", "programming_language"),
    ".php": ("PHP", "programming_language"),
    ".swift": ("Swift", "programming_language"),
    ".kt": ("Kotlin", "programming_language"),
    ".scala": ("Scala", "programming_language"),
    ".sh": ("Shell", "programming_language"),
    ".pl": ("Perl", "programming_language"),
    ".r": ("R", "programming_language"),
    ".yaml": ("YAML", "configuration_format"),
    ".yml": ("YAML", "configuration_format"),
    ".json": ("JSON", "configuration_format"),
    ".xml": ("XML", "configuration_format"),
    ".toml": ("TOML", "configuration_format"),
    ".md": ("Markdown", "documentation_format"),
    ".html": ("HTML", "markup_language"),
    ".css": ("CSS", "stylesheet_language"),
    ".sql": ("SQL", "query_language"),
    ".dockerfile": ("Docker", "containerization"),
}

SHEBANG_MAP: dict[str, tuple[str, str]] = {
    "python": ("Python", "programming_language"),
    "node": ("Node.js", "runtime"),
    "deno": ("Deno", "runtime"),
    "bash": ("Bash", "programming_language"),
    "sh": ("Shell", "programming_language"),
    "ruby": ("Ruby", "programming_language"),
    "perl": ("Perl", "programming_language"),
    "php": ("PHP", "programming_language"),
    "java": ("Java", "programming_language"),
    "go": ("Go", "programming_language"),
    "rust": ("Rust", "programming_language"),
    "swift": ("Swift", "programming_language"),
    "kotlin": ("Kotlin", "programming_language"),
}

DEPENDENCY_PATTERNS: dict[str, tuple[str, str, str]] = {
    "django": ("Django", "framework", "python"),
    "flask": ("Flask", "framework", "python"),
    "fastapi": ("FastAPI", "framework", "python"),
    "spring": ("Spring", "framework", "java"),
    "spring-boot": ("Spring Boot", "framework", "java"),
    "express": ("Express", "framework", "javascript"),
    "react": ("React", "framework", "javascript"),
    "angular": ("Angular", "framework", "typescript"),
    "vue": ("Vue.js", "framework", "javascript"),
    "jquery": ("jQuery", "library", "javascript"),
    "lodash": ("Lodash", "library", "javascript"),
    "axios": ("Axios", "library", "javascript"),
    "pandas": ("pandas", "library", "python"),
    "numpy": ("NumPy", "library", "python"),
    "scikit-learn": ("scikit-learn", "library", "python"),
    "tensorflow": ("TensorFlow", "framework", "python"),
    "pytorch": ("PyTorch", "framework", "python"),
    "requests": ("requests", "library", "python"),
    "httpx": ("httpx", "library", "python"),
    "sqlalchemy": ("SQLAlchemy", "library", "python"),
    "alembic": ("Alembic", "library", "python"),
    "pytest": ("pytest", "testing_framework", "python"),
    "junit": ("JUnit", "testing_framework", "java"),
    "mocha": ("Mocha", "testing_framework", "javascript"),
    "jest": ("Jest", "testing_framework", "javascript"),
    "gunicorn": ("Gunicorn", "server", "python"),
    "nginx": ("Nginx", "server", "infrastructure"),
    "apache": ("Apache HTTP Server", "server", "infrastructure"),
    "postgresql": ("PostgreSQL", "database", "infrastructure"),
    "mysql": ("MySQL", "database", "infrastructure"),
    "mongodb": ("MongoDB", "database", "infrastructure"),
    "redis": ("Redis", "database", "infrastructure"),
    "rabbitmq": ("RabbitMQ", "messaging_system", "infrastructure"),
    "kafka": ("Apache Kafka", "messaging_system", "infrastructure"),
    "docker": ("Docker", "containerization", "infrastructure"),
    "kubernetes": ("Kubernetes", "orchestration", "infrastructure"),
    "aws": ("AWS", "cloud_platform", "infrastructure"),
    "azure": ("Azure", "cloud_platform", "infrastructure"),
    "gcp": ("Google Cloud", "cloud_platform", "infrastructure"),
}

VERSION_PATTERN = re.compile(
    r"(?<![a-zA-Z])(\d+)\.(\d+)(?:\.(\d+))?(?:[-.]\w+(?:\.\d+)?)?"
)

VERSION_LABEL_PATTERN = re.compile(
    r'(?:version|v)\s*[=:]\s*["\']?(\d+\.\d+(?:\.\d+)?)["\']?',
    re.IGNORECASE,
)


def detect_language_from_extension(
    source_reference: str | None,
) -> TechnologyObservation | None:
    if not source_reference:
        return None
    lower = source_reference.lower()
    for ext, (name, category) in LANGUAGE_EXTENSIONS.items():
        if lower.endswith(ext) and (
            len(ext) > 1 or lower.endswith(".r") and lower.rfind(".") == len(lower) - 2
        ):
            return TechnologyObservation(
                technology_name=name,
                technology_category=category,
                detection_method="file_extension",
                confidence="high",
                version=None,
                source_reference=source_reference,
                evidence=f"File extension: {ext}",
            )
    return None


def detect_language_from_shebang(
    content: str, source_reference: str | None
) -> TechnologyObservation | None:
    first = content[:200].strip()
    match = re.match(r"^#!\s*(?:\S+/)?(?:env\s+)?(\w+)", first)
    if not match:
        return None
    key = match.group(1).lower()
    if key in SHEBANG_MAP:
        name, category = SHEBANG_MAP[key]
        return TechnologyObservation(
            technology_name=name,
            technology_category=category,
            detection_method="shebang",
            confidence="high",
            version=None,
            source_reference=source_reference,
            evidence=f"Shebang: #!{match.group(0)}",
        )
    return None


def detect_technologies_from_content(
    content: str,
    source_reference: str | None,
) -> list[TechnologyObservation]:
    obs: list[TechnologyObservation] = []

    first = content[:2000]
    lower = first.lower()

    for pattern, (name, category, tech_domain) in DEPENDENCY_PATTERNS.items():
        if pattern in lower:
            obs.append(
                TechnologyObservation(
                    technology_name=name,
                    technology_category=category,
                    detection_method="content_pattern",
                    confidence="medium",
                    version=None,
                    source_reference=source_reference,
                    evidence=f"Pattern match: '{pattern}' found in content",
                )
            )

    return obs


def extract_versions(
    content: str,
    source_reference: str | None,
) -> list[TechnologyObservation]:
    obs: list[TechnologyObservation] = []

    for match in VERSION_LABEL_PATTERN.finditer(content):
        obs.append(
            TechnologyObservation(
                technology_name="",
                technology_category="version",
                detection_method="version_label",
                confidence="high",
                version=match.group(1),
                source_reference=source_reference,
                evidence=f"Version label: {match.group(0)}",
            )
        )

    found = set()
    for match in VERSION_PATTERN.finditer(content):
        ver = match.group(0)
        full = f"{match.group(1)}.{match.group(2)}"
        if match.group(3):
            full += f".{match.group(3)}"
        if full in found:
            continue
        found.add(full)
        obs.append(
            TechnologyObservation(
                technology_name="",
                technology_category="version",
                detection_method="semantic_version",
                confidence="low",
                version=full,
                source_reference=source_reference,
                evidence=f"Semantic version: {ver}",
            )
        )

    return obs


def discover_technologies(
    content: str,
    artifact_category: str,
    *,
    source_reference: str | None = None,
) -> TechnologyDiscoveryResult:
    observations: list[TechnologyObservation] = []

    lang_from_ext = detect_language_from_extension(source_reference)
    if lang_from_ext:
        observations.append(lang_from_ext)

    lang_from_shebang = detect_language_from_shebang(content, source_reference)
    if lang_from_shebang:
        observations.append(lang_from_shebang)

    content_techs = detect_technologies_from_content(content, source_reference)
    observations.extend(content_techs)

    version_obs = extract_versions(content, source_reference)
    observations.extend(version_obs)

    return TechnologyDiscoveryResult(
        observations=observations,
        artifact_category=artifact_category,
        source_reference=source_reference,
        discovered_at=datetime.now(timezone.utc),
    )
