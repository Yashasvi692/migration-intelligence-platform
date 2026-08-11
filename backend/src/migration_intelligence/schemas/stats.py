from pydantic import BaseModel


class CategoryCount(BaseModel):
    category: str
    count: int


class LifecycleStageCount(BaseModel):
    lifecycle_stage: str
    count: int


class ValidationStatusCount(BaseModel):
    validation_status: str
    count: int


class KnowledgeStatistics(BaseModel):
    total_items: int
    total_published: int
    total_active: int
    total_archived: int
    total_deleted: int
    by_category: list[CategoryCount]
    by_lifecycle_stage: list[LifecycleStageCount]
    by_validation_status: list[ValidationStatusCount]
