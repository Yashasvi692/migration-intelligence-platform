import os
import re
from datetime import datetime, timezone

from migration_intelligence.schemas.config import (
    ConfigurationExtractionResult,
    ConfigurationSetting,
)

SENSITIVE_KEY_PATTERNS = re.compile(
    r"(password|secret|token|api[_-]?key|auth|credential|certificate|jwt|private[_-]?key)",
    re.IGNORECASE,
)

PROPERTY_LINE = re.compile(
    r"^\s*([\w.\-_]+)\s*[=:]\s*(.*?)\s*$",
    re.MULTILINE,
)

ENV_LINE = re.compile(
    r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$",
    re.MULTILINE,
)

INI_SECTION = re.compile(
    r"^\s*\[([^\]]+)\]\s*$",
    re.MULTILINE,
)


def is_sensitive_key(key: str) -> bool:
    return bool(SENSITIVE_KEY_PATTERNS.search(key))


def mask_value(value: str) -> str:
    if len(value) <= 8:
        return "****"
    return value[:4] + "****" + value[-4:]


def _setting(
    key: str,
    value: str,
    category: str,
    source_reference: str | None,
    section: str | None = None,
) -> ConfigurationSetting:
    sensitive = is_sensitive_key(key)
    masked = mask_value(value) if sensitive else value
    return ConfigurationSetting(
        key=key,
        value=masked,
        category=category,
        section=section,
        is_sensitive=sensitive,
        source_reference=source_reference,
        confidence="high",
    )


def _classify_key(key: str) -> str:
    lower = key.lower()
    if SENSITIVE_KEY_PATTERNS.search(key):
        return "security"
    if any(w in lower for w in ("url", "host", "port", "endpoint", "uri")):
        return "endpoint"
    if any(w in lower for w in ("feature", "flag", "enabled", "disable")):
        return "feature_flag"
    if any(w in lower for w in ("env", "environment", "stage", "profile")):
        return "environment"
    if any(w in lower for w in ("log", "logging", "debug")):
        return "logging"
    return "property"


def parse_properties(
    content: str,
    source_reference: str | None,
) -> list[ConfigurationSetting]:
    settings: list[ConfigurationSetting] = []
    for match in PROPERTY_LINE.finditer(content):
        key = match.group(1).strip()
        value = match.group(2).strip()
        category = _classify_key(key)
        settings.append(_setting(key, value, category, source_reference))
    return settings


def parse_env_content(
    content: str,
    source_reference: str | None,
) -> list[ConfigurationSetting]:
    settings: list[ConfigurationSetting] = []
    for match in ENV_LINE.finditer(content):
        key = match.group(1).strip()
        value = match.group(2).strip()
        category = _classify_key(key)
        settings.append(_setting(key, value, category, source_reference))
    return settings


def parse_ini_content(
    content: str,
    source_reference: str | None,
) -> list[ConfigurationSetting]:
    settings: list[ConfigurationSetting] = []
    current_section: str | None = None
    for line in content.splitlines():
        sec_match = INI_SECTION.match(line)
        if sec_match:
            current_section = sec_match.group(1).strip()
            continue
        prop_match = PROPERTY_LINE.match(line)
        if prop_match:
            key = prop_match.group(1).strip()
            value = prop_match.group(2).strip()
            category = _classify_key(key)
            settings.append(
                _setting(
                    key, value, category, source_reference, section=current_section
                )
            )
    return settings


CONFIG_FILENAME_MAP: dict[str, str] = {
    ".env": "env",
}
CONFIG_EXTENSION_MAP: dict[str, str] = {
    ".properties": "properties",
    ".ini": "ini",
    ".cfg": "ini",
    ".conf": "ini",
}


def detect_file_type(source_reference: str | None) -> str:
    if not source_reference:
        return "unknown"
    basename = os.path.basename(source_reference.lower())
    if basename in CONFIG_FILENAME_MAP:
        return CONFIG_FILENAME_MAP[basename]
    _, ext = os.path.splitext(basename)
    return CONFIG_EXTENSION_MAP.get(ext, "unknown")


def extract_configuration(
    content: str,
    artifact_category: str,
    *,
    source_reference: str | None = None,
) -> ConfigurationExtractionResult:
    file_type = detect_file_type(source_reference)
    settings: list[ConfigurationSetting] = []

    if file_type == "properties":
        settings = parse_properties(content, source_reference)
    elif file_type == "env":
        settings = parse_env_content(content, source_reference)
    elif file_type == "ini":
        settings = parse_ini_content(content, source_reference)
    else:
        settings = parse_properties(content, source_reference)

    return ConfigurationExtractionResult(
        settings=settings,
        file_type=file_type,
        artifact_category=artifact_category,
        source_reference=source_reference,
        extracted_at=datetime.now(timezone.utc),
    )
