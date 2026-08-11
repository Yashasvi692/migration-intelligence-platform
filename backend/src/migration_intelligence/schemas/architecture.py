from datetime import datetime

from pydantic import BaseModel


class ArchitectureObservation(BaseModel):
    observation_type: str
    name: str
    category: str
    detection_method: str
    confidence: str
    source_reference: str | None
    evidence: str | None


class ArchitectureDiscoveryResult(BaseModel):
    observations: list[ArchitectureObservation]
    artifact_category: str
    source_reference: str | None
    discovered_at: datetime
