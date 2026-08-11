import os
import re
from datetime import datetime, timezone

from migration_intelligence.schemas.architecture import (
    ArchitectureDiscoveryResult,
    ArchitectureObservation,
)

PYTHON_MODULE_DECL = re.compile(
    r"from\s+(\w+(?:\.\w+)*)\s+import",
    re.MULTILINE,
)

JAVA_PACKAGE = re.compile(
    r"^package\s+(\w+(?:\.\w+)*)\s*;",
    re.MULTILINE,
)

JAVA_ANNOTATION = re.compile(
    r"@(RestController|Controller|Service|Repository|Component|SpringBootApplication|Configuration|FeignClient|EnableEurekaClient|EnableDiscoveryClient|EnableFeignClients)\b",
)

PYTHON_FRAMEWORK_PATTERNS: dict[str, tuple[str, str, str]] = {
    r"Flask\s*\(": ("Flask", "framework", "web_framework"),
    r"FastAPI\s*\(": ("FastAPI", "framework", "web_framework"),
    r"Blueprint\s*\(": ("Blueprint", "pattern", "module_router"),
    r"@app\.route\s*\(": ("REST API", "pattern", "api_endpoint"),
    r"class\s+\w+Service\b": ("Service Layer", "layer", "business_logic"),
    r"class\s+\w+Controller\b": ("Controller Layer", "layer", "presentation"),
    r"class\s+\w+Repository\b": ("Repository Layer", "layer", "data_access"),
}

JAVA_FRAMEWORK_PATTERNS: dict[str, tuple[str, str, str]] = {
    r"extends\s+\w+Service(?:Impl)?\b": ("Service Layer", "layer", "business_logic"),
    r"implements\s+\w+Repository\b": ("Repository Layer", "layer", "data_access"),
    r"extends\s+\w+Controller\b": ("Controller Layer", "layer", "presentation"),
    r"JdbcTemplate|EntityManager|JpaRepository|CrudRepository": (
        "Data Access Layer",
        "layer",
        "data_access",
    ),
    r"RestTemplate|WebClient|FeignClient": (
        "HTTP Client",
        "pattern",
        "integration",
    ),
}

JS_FRAMEWORK_PATTERNS: dict[str, tuple[str, str, str]] = {
    r"(?:express|Express)\s*\(\s*\)": ("Express", "framework", "web_framework"),
    r"express\.Router\s*\(\s*\)": ("Express Router", "pattern", "module_router"),
    r"app\.(?:get|post|put|delete|patch|use)\s*\(": (
        "REST API",
        "pattern",
        "api_endpoint",
    ),
    r"module\.exports": ("Module Export", "pattern", "module_definition"),
    r"import\s+.*\b(NgModule|Component|Injectable|Module)\b": (
        "Angular Module",
        "pattern",
        "module_definition",
    ),
    r"@Controller|@Service|@Repository|@Component": (
        "Bean Component",
        "pattern",
        "dependency_injection",
    ),
}


def _make_obs(
    observation_type: str,
    name: str,
    category: str,
    detection_method: str,
    confidence: str,
    source_reference: str | None,
    evidence: str,
) -> ArchitectureObservation:
    return ArchitectureObservation(
        observation_type=observation_type,
        name=name,
        category=category,
        detection_method=detection_method,
        confidence=confidence,
        source_reference=source_reference,
        evidence=evidence,
    )


def _source_name(source_reference: str | None) -> str:
    if source_reference:
        return os.path.basename(source_reference)
    return "unknown"


SERVICE_NAME_PATTERNS: dict[str, tuple[str, str, str]] = {
    "controller": ("Controller", "layer", "presentation"),
    "controllers": ("Controller", "layer", "presentation"),
    "service": ("Service", "layer", "business_logic"),
    "services": ("Service", "layer", "business_logic"),
    "repository": ("Repository", "layer", "data_access"),
    "repositories": ("Repository", "layer", "data_access"),
    "repo": ("Repository", "layer", "data_access"),
    "repos": ("Repository", "layer", "data_access"),
    "model": ("Model", "layer", "domain"),
    "models": ("Model", "layer", "domain"),
    "middleware": ("Middleware", "layer", "infrastructure"),
    "middlewares": ("Middleware", "layer", "infrastructure"),
    "router": ("Router", "pattern", "routing"),
    "routers": ("Router", "pattern", "routing"),
    "route": ("Router", "pattern", "routing"),
    "routes": ("Router", "pattern", "routing"),
    "config": ("Configuration", "layer", "infrastructure"),
    "configs": ("Configuration", "layer", "infrastructure"),
    "util": ("Utility", "layer", "infrastructure"),
    "utils": ("Utility", "layer", "infrastructure"),
    "dto": ("DTO", "layer", "domain"),
    "dtos": ("DTO", "layer", "domain"),
}

MVC_INDICATORS: dict[str, str] = {
    "controller": "Controller",
    "view": "View",
    "model": "Model",
    "template": "View",
}

LAYER_INDICATORS: list[str] = [
    "service",
    "repository",
    "controller",
    "middleware",
    "config",
]


def identify_from_filename(
    source_reference: str | None,
) -> list[ArchitectureObservation]:
    if not source_reference:
        return []
    obs: list[ArchitectureObservation] = []
    lower = source_reference.lower()
    parts = lower.replace("\\", "/").split("/")
    seen_segments: set[str] = set()

    for part in parts:
        segment = re.sub(r"\.[a-z0-9]+$", "", part)
        candidates = [segment] + re.split(r"[-_]", segment)
        for candidate in candidates:
            if candidate in SERVICE_NAME_PATTERNS and candidate not in seen_segments:
                seen_segments.add(candidate)
                name, obs_type, cat = SERVICE_NAME_PATTERNS[candidate]
                obs.append(
                    _make_obs(
                        observation_type="service",
                        name=name,
                        category=obs_type,
                        detection_method="filename_pattern",
                        confidence="high",
                        source_reference=source_reference,
                        evidence=f"Filename matches {obs_type} pattern: {candidate}",
                    )
                )
    if len(parts) >= 2:
        module_path = "/".join(parts[:-1])
        obs.append(
            _make_obs(
                observation_type="module",
                name=module_path,
                category="module",
                detection_method="filepath",
                confidence="high",
                source_reference=source_reference,
                evidence=f"File located in module path: {module_path}",
            )
        )

    return obs


def detect_mvc_style(
    source_reference: str | None,
    content: str,
) -> list[ArchitectureObservation]:
    obs: list[ArchitectureObservation] = []
    if not source_reference:
        return obs
    lower = source_reference.lower()
    first_500 = content[:500].lower()

    found_styles: set[str] = set()

    for indicator, style_name in MVC_INDICATORS.items():
        if indicator in lower:
            found_styles.add(style_name)

    has_service = any(w in lower for w in LAYER_INDICATORS)
    has_imports = bool(re.search(r"(?:import|from|require)\s", first_500))

    if len(found_styles) >= 1:
        obs.append(
            _make_obs(
                observation_type="style",
                name="Model-View-Controller",
                category="architectural_style",
                detection_method="naming_convention",
                confidence="high",
                source_reference=source_reference,
                evidence=f"Detected MVC layers: {', '.join(sorted(found_styles))}",
            )
        )

    if has_service and has_imports:
        obs.append(
            _make_obs(
                observation_type="style",
                name="Layered Architecture",
                category="architectural_style",
                detection_method="naming_convention",
                confidence="medium",
                source_reference=source_reference,
                evidence="Project structure suggests layered architecture",
            )
        )

    return obs


def identify_python_architecture(
    content: str,
    source_reference: str | None,
) -> list[ArchitectureObservation]:
    obs: list[ArchitectureObservation] = []

    for pattern, (name, obs_type, cat) in PYTHON_FRAMEWORK_PATTERNS.items():
        if re.search(pattern, content):
            obs.append(
                _make_obs(
                    observation_type=obs_type,
                    name=name,
                    category=cat,
                    detection_method="content_pattern",
                    confidence="high",
                    source_reference=source_reference,
                    evidence=f"Python pattern match: {pattern}",
                )
            )

    for match in PYTHON_MODULE_DECL.finditer(content):
        module = match.group(1)
        obs.append(
            _make_obs(
                observation_type="module",
                name=module,
                category="dependency_module",
                detection_method="import_statement",
                confidence="high",
                source_reference=source_reference,
                evidence=f"Imports from module: {module}",
            )
        )

    return obs


def identify_java_architecture(
    content: str,
    source_reference: str | None,
) -> list[ArchitectureObservation]:
    obs: list[ArchitectureObservation] = []

    pkg_match = JAVA_PACKAGE.search(content)
    if pkg_match:
        obs.append(
            _make_obs(
                observation_type="module",
                name=pkg_match.group(1),
                category="package",
                detection_method="package_declaration",
                confidence="high",
                source_reference=source_reference,
                evidence=f"Package: {pkg_match.group(1)}",
            )
        )

    for match in JAVA_ANNOTATION.finditer(content):
        annotation = match.group(1)
        name_map = {
            "RestController": "REST Controller",
            "Controller": "Controller",
            "Service": "Service",
            "Repository": "Repository",
            "Component": "Component",
            "SpringBootApplication": "Spring Boot Application",
            "Configuration": "Configuration",
            "FeignClient": "Feign Client",
            "EnableEurekaClient": "Eureka Client",
            "EnableDiscoveryClient": "Discovery Client",
            "EnableFeignClients": "Feign Clients",
        }
        readable = name_map.get(annotation, annotation)
        obs.append(
            _make_obs(
                observation_type="service",
                name=readable,
                category="annotation",
                detection_method="annotation",
                confidence="high",
                source_reference=source_reference,
                evidence=f"Annotation: @{annotation}",
            )
        )

    for pattern, (name, obs_type, cat) in JAVA_FRAMEWORK_PATTERNS.items():
        if re.search(pattern, content):
            obs.append(
                _make_obs(
                    observation_type=obs_type,
                    name=name,
                    category=cat,
                    detection_method="content_pattern",
                    confidence="high",
                    source_reference=source_reference,
                    evidence=f"Java pattern match: {pattern}",
                )
            )

    return obs


def identify_javascript_architecture(
    content: str,
    source_reference: str | None,
) -> list[ArchitectureObservation]:
    obs: list[ArchitectureObservation] = []

    for pattern, (name, obs_type, cat) in JS_FRAMEWORK_PATTERNS.items():
        if re.search(pattern, content):
            obs.append(
                _make_obs(
                    observation_type=obs_type,
                    name=name,
                    category=cat,
                    detection_method="content_pattern",
                    confidence="high",
                    source_reference=source_reference,
                    evidence=f"JavaScript pattern match: {pattern}",
                )
            )

    return obs


def detect_integration_points(
    content: str,
    source_reference: str | None,
) -> list[ArchitectureObservation]:
    obs: list[ArchitectureObservation] = []

    patterns: dict[str, tuple[str, str]] = {
        r"https?://(?:[a-zA-Z]|\d|[$-_@.&+])+": ("HTTP Endpoint", "integration"),
        r"(?:connect|create_engine|psycopg2|mysql\.connector|pg8000|aiosqlite|sqlite3)\b": (
            "Database Connection",
            "integration",
        ),
        r"(?:redis|Redis|boto3|kafka|pika|amqp|pulsar)\b": (
            "Message Queue / Cache",
            "integration",
        ),
        r"(?:requests\.|httpx\.|aiohttp\.|urllib\.|axios\.|fetch\s*\()": (
            "HTTP Client",
            "integration",
        ),
        r"(?:jdbc:|Datasource|DataSource|ConnectionFactory|MongoClient|Jedis|KafkaConsumer|KafkaProducer)\b": (
            "Data Source / Queue",
            "integration",
        ),
    }

    for pattern, (name, cat) in patterns.items():
        if re.search(pattern, content):
            obs.append(
                _make_obs(
                    observation_type="integration_point",
                    name=name,
                    category=cat,
                    detection_method="content_pattern",
                    confidence="medium",
                    source_reference=source_reference,
                    evidence=f"Integration pattern match: {name}",
                )
            )

    return obs


def discover_architecture(
    content: str,
    artifact_category: str,
    *,
    source_reference: str | None = None,
) -> ArchitectureDiscoveryResult:
    observations: list[ArchitectureObservation] = []

    filename_obs = identify_from_filename(source_reference)
    observations.extend(filename_obs)

    mvc_obs = detect_mvc_style(source_reference, content)
    observations.extend(mvc_obs)

    integration_obs = detect_integration_points(content, source_reference)
    observations.extend(integration_obs)

    if source_reference:
        lower = source_reference.lower()
        if lower.endswith(".py"):
            observations.extend(identify_python_architecture(content, source_reference))
        elif lower.endswith(".java"):
            observations.extend(identify_java_architecture(content, source_reference))
        elif lower.endswith((".js", ".jsx", ".ts", ".tsx")):
            observations.extend(
                identify_javascript_architecture(content, source_reference)
            )

    return ArchitectureDiscoveryResult(
        observations=observations,
        artifact_category=artifact_category,
        source_reference=source_reference,
        discovered_at=datetime.now(timezone.utc),
    )
