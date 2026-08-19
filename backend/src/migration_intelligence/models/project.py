import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from migration_intelligence.core.database import Base

if TYPE_CHECKING:
    from migration_intelligence.models.context import Context
    from migration_intelligence.models.intelligence import MigrationIntelligence


class ProjectStatus(str, enum.Enum):
    CREATED = "created"
    ACTIVE = "active"
    ANALYZED = "analyzed"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class Project(Base):
    __tablename__ = "project"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_technology: Mapped[str | None] = mapped_column(String(255), nullable=True)
    target_technology: Mapped[str | None] = mapped_column(String(255), nullable=True)
    current_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    target_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, name="project_status"),
        nullable=False,
        default=ProjectStatus.CREATED,
    )
    priority: Mapped[int | None] = mapped_column(Integer, nullable=True)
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
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    contexts: Mapped[list["Context"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    migration_intelligences: Mapped[list["MigrationIntelligence"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
