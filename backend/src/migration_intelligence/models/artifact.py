import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from migration_intelligence.core.database import Base


class ArtifactCategory(str, enum.Enum):
    SOURCE = "source"
    CONFIGURATION = "configuration"
    DEPENDENCY = "dependency"
    DOCUMENTATION = "documentation"
    INFRASTRUCTURE = "infrastructure"
    USER_CONTEXT = "user_context"


class IntakeStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class IntakeArtifact(Base):
    __tablename__ = "intake_artifact"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project.id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[ArtifactCategory] = mapped_column(
        Enum(ArtifactCategory, name="artifact_category"),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    connector_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifact_metadata: Mapped[str | None] = mapped_column(
        "metadata", Text, nullable=True
    )
    status: Mapped[IntakeStatus] = mapped_column(
        Enum(IntakeStatus, name="intake_status"),
        nullable=False,
        default=IntakeStatus.PENDING,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
