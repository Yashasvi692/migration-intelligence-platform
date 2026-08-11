from datetime import datetime

from pydantic import BaseModel


class NormalizedArtifact(BaseModel):
    content: str
    encoding: str
    line_count: int
    character_count: int
    detected_type: str | None
    file_extension: str | None
    original_content_hash: str
    category: str
    source_reference: str | None
    connector_reference: str | None
    original_metadata: str | None
    normalized_at: datetime
