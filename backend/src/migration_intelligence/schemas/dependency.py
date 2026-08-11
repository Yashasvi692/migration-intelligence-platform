from datetime import datetime

from pydantic import BaseModel


class DependencyObservation(BaseModel):
    source_component: str
    target_component: str
    dependency_type: str
    category: str
    confidence: str
    version_specifier: str | None
    source_reference: str | None
    evidence: str | None


class DependencyAnalysisResult(BaseModel):
    dependencies: list[DependencyObservation]
    artifact_category: str
    source_reference: str | None
    analyzed_at: datetime
