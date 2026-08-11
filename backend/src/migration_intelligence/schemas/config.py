from datetime import datetime

from pydantic import BaseModel


class ConfigurationSetting(BaseModel):
    key: str
    value: str
    category: str
    section: str | None
    is_sensitive: bool
    source_reference: str | None
    confidence: str


class ConfigurationExtractionResult(BaseModel):
    settings: list[ConfigurationSetting]
    file_type: str
    artifact_category: str
    source_reference: str | None
    extracted_at: datetime
