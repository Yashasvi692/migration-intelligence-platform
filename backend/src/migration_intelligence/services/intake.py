import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from migration_intelligence.models.artifact import (
    ArtifactCategory,
    IntakeArtifact,
    IntakeStatus,
)
from migration_intelligence.schemas.artifact import IntakeCreate

SUPPORTED_CATEGORIES = frozenset(c.value for c in ArtifactCategory)


def validate_artifact_category(category: str) -> bool:
    return category in SUPPORTED_CATEGORIES


async def intake_artifact(
    session: AsyncSession,
    data: IntakeCreate,
) -> IntakeArtifact:
    category = data.category

    if not validate_artifact_category(category):
        raise ValueError(
            f"Unsupported artifact category: {category}. "
            f"Supported categories: {sorted(SUPPORTED_CATEGORIES)}"
        )

    artifact = IntakeArtifact(
        id=uuid.uuid4(),
        project_id=data.project_id,
        category=ArtifactCategory(category),
        content=data.content,
        source_reference=data.source_reference,
        connector_reference=data.connector_reference,
        artifact_metadata=data.artifact_metadata,
        status=IntakeStatus.PENDING,
    )
    session.add(artifact)
    await session.commit()
    await session.refresh(artifact)
    return artifact
