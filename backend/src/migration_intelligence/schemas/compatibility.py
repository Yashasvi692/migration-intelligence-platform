from pydantic import BaseModel, Field


class TechnologyCompatibilityResult(BaseModel):
    source_technology: str
    target_technology: str
    compatible: bool = True
    confidence: str = "medium"
    notes: list[str] = Field(default_factory=list)
    supporting_knowledge_ids: list[str] = Field(default_factory=list)


class DependencyCompatibilityResult(BaseModel):
    dependency_name: str
    source_version: str | None = None
    target_version: str | None = None
    compatible: bool = True
    breaking_change: bool = False
    notes: list[str] = Field(default_factory=list)


class ArchitectureCompatibilityResult(BaseModel):
    pattern_name: str
    compatible: bool = True
    notes: list[str] = Field(default_factory=list)


class EnvironmentCompatibilityResult(BaseModel):
    runtime_name: str
    source_value: str | None = None
    target_value: str | None = None
    compatible: bool = True
    notes: list[str] = Field(default_factory=list)


class CompatibilityReport(BaseModel):
    technology_results: list[TechnologyCompatibilityResult] = Field(
        default_factory=list
    )
    dependency_results: list[DependencyCompatibilityResult] = Field(
        default_factory=list
    )
    architecture_results: list[ArchitectureCompatibilityResult] = Field(
        default_factory=list
    )
    environment_results: list[EnvironmentCompatibilityResult] = Field(
        default_factory=list
    )
    overall_compatible: bool = True
    blocking_issues: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    confidence: str = "medium"
