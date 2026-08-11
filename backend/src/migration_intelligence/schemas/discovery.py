from datetime import datetime

from pydantic import BaseModel


class TechnologyObservation(BaseModel):
    technology_name: str
    technology_category: str
    detection_method: str
    confidence: str
    version: str | None
    source_reference: str | None
    evidence: str | None


class TechnologyDiscoveryResult(BaseModel):
    observations: list[TechnologyObservation]
    artifact_category: str
    source_reference: str | None
    discovered_at: datetime
