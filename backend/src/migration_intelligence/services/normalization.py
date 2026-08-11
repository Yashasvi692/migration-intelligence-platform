import hashlib
import json
import os
from datetime import datetime, timezone

from migration_intelligence.schemas.normalization import NormalizedArtifact


def normalize_encoding(content: str) -> str:
    return content.encode("utf-8", errors="replace").decode("utf-8")


def normalize_line_endings(content: str) -> str:
    return content.replace("\r\n", "\n").replace("\r", "\n")


def normalize_bom(content: str) -> str:
    if content and content[0] == "\ufeff":
        return content[1:]
    return content


def normalize_content(content: str) -> str:
    result = normalize_encoding(content)
    result = normalize_bom(result)
    result = normalize_line_endings(result)
    return result


def compute_content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def detect_content_type(content: str) -> str | None:
    stripped = content.strip()
    if not stripped:
        return None
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            json.loads(stripped)
            return "json"
        except (ValueError, TypeError):
            pass
    if stripped.startswith("<") and stripped.endswith(">"):
        return "xml"
    if stripped.startswith("---") or (
        ":" in stripped.split("\n")[0] if "\n" in stripped else ":" in stripped
    ):
        return "yaml"
    return "plain"


def extract_file_extension(source_reference: str | None) -> str | None:
    if not source_reference:
        return None
    _, ext = os.path.splitext(source_reference)
    return ext.lower() if ext else None


def extract_metadata(
    content: str,
    source_reference: str | None,
) -> dict:
    return {
        "line_count": content.count("\n")
        + (1 if content and not content.endswith("\n") else 0),
        "character_count": len(content),
        "detected_type": detect_content_type(content),
        "file_extension": extract_file_extension(source_reference),
    }


def normalize_artifact(
    content: str,
    category: str,
    *,
    source_reference: str | None = None,
    connector_reference: str | None = None,
    original_metadata: str | None = None,
) -> NormalizedArtifact:
    original_hash = compute_content_hash(content)
    normalized = normalize_content(content)
    metadata = extract_metadata(normalized, source_reference)

    return NormalizedArtifact(
        content=normalized,
        encoding="utf-8",
        line_count=metadata["line_count"],
        character_count=metadata["character_count"],
        detected_type=metadata["detected_type"],
        file_extension=metadata["file_extension"],
        original_content_hash=original_hash,
        category=category,
        source_reference=source_reference,
        connector_reference=connector_reference,
        original_metadata=original_metadata,
        normalized_at=datetime.now(timezone.utc),
    )
